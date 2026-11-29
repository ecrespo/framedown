"""Public Python API (API §D): load, validate, plan, snapshot, render."""

import tempfile
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from importlib.resources import files
from pathlib import Path
from typing import Any, Literal

from framedown.audio.mix import TRACK_SUBTITLES, Track, mix_audio, mux_audio, mux_tracks
from framedown.audio.narration import CACHE_DIR, NarrationAudio, has_narration, synthesize_narration
from framedown.captions import build_cues, cue_findings, fill_timings, write_captions
from framedown.check import overflow_findings, static_findings
from framedown.compile import compile_html, write_build
from framedown.config import Config, load_config
from framedown.encode import FrameEncoder
from framedown.export import write_composition, write_player
from framedown.export.marp import write_marp
from framedown.i18n.apply import localize
from framedown.i18n.translate import CatalogUpdate, translate_video
from framedown.i18n.translators import select_translator
from framedown.importers.marp import marp_to_framedown
from framedown.media.video import has_audio
from framedown.parse.loader import load, loads, parse_document
from framedown.plugins import available, get, get_layout, get_theme
from framedown.render import BrowserSession, ProgressCallback, ProgressEvent, capture_frames, in_thread
from framedown.render.snapshot import resolve_times, take_snapshots
from framedown.render.workers import capture_parallel
from framedown.security import check_limits, confine
from framedown.spec.errors import FormatError, FramedownError, RenderError
from framedown.spec.models import CaptionCue, Clip, Diagnostic, Timeline, Video
from framedown.timeline import build_timeline
from framedown.tts import select_engine

Quality = Literal["draft", "final"]


@dataclass
class RenderResult:
    outputs: list[Path]
    duration: float
    frames: int
    diagnostics: list[Diagnostic] = field(default_factory=list)


def _base_dir(video: Video) -> Path:
    return Path(video.base_dir).resolve()


def _stem(video: Video) -> str:
    return Path(video.source_path).stem if video.source_path else "video"


def check_plugins(video: Video) -> list[Diagnostic]:
    """Diagnostics for unknown theme / layouts (FD-E010, FD-E011)."""
    diagnostics: list[Diagnostic] = []
    themes = available("framedown.themes")
    if video.theme not in themes:
        diagnostics.append(
            Diagnostic(
                code="FD-E010",
                severity="error",
                message=f"unknown theme {video.theme!r}; available: {', '.join(themes)}",
                file=video.source_path,
                line=1,
            )
        )
    layouts = available("framedown.layouts")
    for scene in video.scenes:
        if scene.layout not in layouts:
            diagnostics.append(
                Diagnostic(
                    code="FD-E011",
                    severity="error",
                    message=f"unknown layout {scene.layout!r}; available: {', '.join(layouts)}",
                    file=video.source_path,
                    line=scene.line,
                    scene=scene.id,
                )
            )
    return diagnostics


def validate(source: str | Path, *, text: str | None = None) -> list[Diagnostic]:
    """Return every diagnostic for a file (or for ``text``); empty when the file is clean."""
    path = Path(source)
    content = text if text is not None else path.read_text(encoding="utf-8")
    result = parse_document(content, file=str(path), base_dir=path.parent)
    diagnostics = list(result.diagnostics)
    if result.video is not None:
        diagnostics += check_plugins(result.video)
        diagnostics += build_timeline(result.video)[1]
    return diagnostics


def check(source: str | Path, *, text: str | None = None, render: bool = False) -> list[Diagnostic]:
    """Validation plus content checks (REQ-CHK-001); ``render`` adds the browser overflow rule."""
    diagnostics = validate(source, text=text)
    if any(d.severity == "error" for d in diagnostics):
        return diagnostics
    path = Path(source)
    video = parse_document(
        text if text is not None else path.read_text(encoding="utf-8"), file=str(path), base_dir=path.parent
    ).video
    if video is None:  # pragma: no cover - validate reported no error
        return diagnostics
    diagnostics += static_findings(video)
    diagnostics += _caption_findings(video)
    if render and not any(d.severity == "error" for d in diagnostics):
        config, timeline = _prepare(video, None)
        with tempfile.TemporaryDirectory(prefix="framedown-") as tmp:
            html = _build(video, timeline, config, Path(tmp))
            diagnostics += overflow_findings(video, timeline, html)
    return diagnostics


def _caption_findings(video: Video) -> list[Diagnostic]:
    """FD-W301/W302 when a non-cloud TTS engine is available; skipped otherwise."""
    if not has_narration(video, video.lang) or video.captions == "off":
        return []
    config = load_config(_base_dir(video))
    try:
        audio = _narration(video, config, video.lang, None, False)
    except FramedownError:
        return []
    audio, found = fill_timings(video, audio, video.lang)
    timeline, _ = build_timeline(video, narration=audio)
    return found + cue_findings(build_cues(timeline.audio, lang=video.lang))


def check_lang(video: Video, lang: str | None) -> str:
    """The output language: the source language or one listed in ``languages`` (REQ-MCP-008)."""
    if lang is None:
        return video.lang
    allowed = [video.lang, *video.languages]
    if lang not in allowed:
        raise FormatError(
            [
                Diagnostic(
                    code="FD-E013",
                    severity="error",
                    message=f"language {lang!r} is not in this video (available: {', '.join(dict.fromkeys(allowed))})",
                    file=video.source_path,
                    line=1,
                )
            ]
        )
    return lang


def plan(
    video: Video,
    *,
    lang: str | None = None,
    narration: Mapping[str, NarrationAudio] | None = None,
    durations: Mapping[str, float] | None = None,
) -> Timeline:
    """Timeline of ``video``; with ``narration`` audio, ``duration: auto`` scenes fit their speech."""
    output_lang = check_lang(video, lang)
    errors = check_plugins(video)
    if errors:
        raise FormatError(errors)
    timeline, _ = build_timeline(video, narration=narration, lang=output_lang, durations=durations)
    return timeline


def plan_json(timeline: Timeline) -> dict[str, Any]:
    return timeline.model_dump(mode="json", exclude={"animations", "audio"})


def draft_size(width: int, height: int) -> tuple[int, int]:
    """Half resolution rounded down to even numbers, at least 16 px (API §B draft preset)."""
    return max(16, width // 4 * 2), max(16, height // 4 * 2)


def _prepare(
    video: Video,
    config: Config | None,
    lang: str | None = None,
    narration: Mapping[str, NarrationAudio] | None = None,
) -> tuple[Config, Timeline]:
    config = config or load_config(_base_dir(video))
    timeline = plan(video, lang=lang, narration=narration)
    check_limits(timeline, config)
    return config, timeline


def engine_name(video: Video, config: Config, tts: str | None) -> str:
    """``--tts`` > front-matter ``tts`` > ``[tts] engine`` in framedown.toml > ``auto``."""
    if tts:
        return tts
    if video.tts != "auto":
        return video.tts
    return config.tts.engine


def _narration(
    video: Video, config: Config, lang: str, tts: str | None, allow_cloud: bool
) -> dict[str, NarrationAudio]:
    """Synthesize (or reuse cached) narration for ``lang``; no engine is needed without narration."""
    if not has_narration(video, lang):
        return {}
    engine = select_engine(
        engine_name(video, config, tts), allow_cloud=allow_cloud or config.security.allow_cloud
    )
    return synthesize_narration(video, lang=lang, engine=engine, cache_dir=config.root / CACHE_DIR)


def _resolver(video: Video, config: Config) -> Callable[[str], Path]:
    base = _base_dir(video)
    return lambda src: confine(src, config.root, base=base)


VIDEO_CACHE = Path(".framedown") / "cache" / "video"


def _frames_cache(config: Config) -> Path:
    return config.root / VIDEO_CACHE


def _build(
    video: Video, timeline: Timeline, config: Config, out_dir: Path, captions: Sequence[CaptionCue] = ()
) -> Path:
    path, _ = write_build(
        video,
        timeline,
        out_dir,
        resolve=_resolver(video, config),
        captions=captions,
        cache_dir=_frames_cache(config),
    )
    return path


TEMPLATES = Path(str(files("framedown.templates")))


def templates() -> list[str]:
    return sorted(p.name for p in TEMPLATES.iterdir() if p.is_dir() and not p.name.startswith("_"))


def init(directory: str | Path = ".", *, template: str = "explainer", force: bool = False) -> list[Path]:
    """Create ``video.md`` and ``framedown.toml`` from a template (REQ-CLI-007)."""
    if template not in templates():
        raise FormatError(
            [
                Diagnostic(
                    code="FD-E013",
                    severity="error",
                    message=f"unknown template {template!r}; available: {', '.join(templates())}",
                )
            ]
        )
    target = Path(directory)
    sources = sorted(p for p in (TEMPLATES / template).iterdir() if p.is_file())
    existing = [target / p.name for p in sources if (target / p.name).exists()]
    if existing and not force:
        raise FormatError(
            [
                Diagnostic(
                    code="FD-E013",
                    severity="error",
                    message=f"{', '.join(str(p) for p in existing)} already exists; use --force to overwrite",
                )
            ]
        )
    target.mkdir(parents=True, exist_ok=True)
    written = []
    for source in sources:
        destination = target / source.name
        destination.write_bytes(source.read_bytes())
        written.append(destination)
    return written


def list_layouts() -> list[dict[str, Any]]:
    entries = []
    for name in available("framedown.layouts"):
        layout = get_layout(name)
        entries.append(
            {"name": name, "description": layout.description, "phase": getattr(layout, "phase", 1)}
        )
    return entries


def list_themes() -> list[dict[str, Any]]:
    return [{"name": n, "description": get_theme(n).description} for n in available("framedown.themes")]


def list_voices(lang: str | None = None, engine: str | None = None) -> list[dict[str, Any]]:
    """Voices of the installed TTS plugins (none until a TTS engine is installed, Phase 3)."""
    voices: list[dict[str, Any]] = []
    for name in available("framedown.tts"):
        if engine and name != engine:
            continue
        plugin = get("framedown.tts", name, code="FD-E600", label="TTS engine")
        for voice in getattr(plugin, "voices", lambda _lang: [])(lang):
            voices.append({"engine": name, **voice})
    return voices


def translate(
    video: Video,
    to: list[str],
    *,
    engine: str | None = None,
    config: Config | None = None,
    allow_cloud: bool = False,
) -> list[CatalogUpdate]:
    """Fill ``i18n/<lang>.yaml`` for each language in ``to`` (REQ-I18N-002)."""
    config = config or load_config(_base_dir(video))
    translator = select_translator(engine, config, allow_cloud=allow_cloud)
    return translate_video(video, to, translator)


def preview_page(path: Path, *, lang: str | None = None) -> str:
    """Compiled page of the file at ``path`` (live preview); media are embedded."""
    video = load(path)
    video, _ = localize(video, check_lang(video, lang))
    config, timeline = _prepare(video, None, lang)
    return compile_html(
        video, timeline, resolve=_resolver(video, config), cache_dir=_frames_cache(config)
    ).html


@dataclass(frozen=True)
class Preview:
    path: Path
    duration: float


def tts_preview(
    text: str,
    *,
    output: Path,
    voice: str | None = None,
    lang: str = "en",
    engine: str | None = None,
    config: Config | None = None,
    allow_cloud: bool = False,
) -> Preview:
    """Synthesize ``text`` to a WAV to audition a voice (REQ-AUD-007)."""
    config = config or load_config(output.parent if output.parent.exists() else Path("."))
    tts = select_engine(engine or config.tts.engine, allow_cloud=allow_cloud or config.security.allow_cloud)
    speech = tts.synthesize(text, voice=voice, lang=lang)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(speech.wav)
    return Preview(path=output, duration=speech.duration)


ExportFormat = Literal["html", "hyperframes", "marp"]


def export(
    video: Video, format: ExportFormat, *, output: Path | None = None, config: Config | None = None
) -> Path:
    """Write an export and return its main file (``index.html``)."""
    config, timeline = _prepare(video, config)
    target = confine(output or Path(f"{_stem(video)}-{format}"), config.root, base=_base_dir(video))
    if format == "html":
        page = compile_html(
            video, timeline, resolve=_resolver(video, config), cache_dir=_frames_cache(config)
        ).html
        return write_player(page, target)
    if format == "hyperframes":
        resolve = _resolver(video, config)
        page = compile_html(
            video, timeline, resolve=resolve, host="hyperframes", cache_dir=_frames_cache(config)
        ).html
        return write_composition(page, video, timeline, target, resolve)
    if format == "marp":
        if not video.source_path:
            raise FormatError(
                [
                    Diagnostic(
                        code="FD-E013",
                        severity="error",
                        message="Marp export needs a video loaded from a file",
                    )
                ]
            )
        source = Path(video.source_path).read_text(encoding="utf-8")
        return write_marp(source, target, lang=video.lang)
    raise FormatError(
        [Diagnostic(code="FD-E013", severity="error", message=f"unknown export format {format!r}")]
    )


def import_marp(
    source: str | Path, *, output: str | Path | None = None, force: bool = False, config: Config | None = None
) -> Path:
    """Convert a Marp deck to framedown Markdown, validate it and write it (REQ-EXP-003)."""
    path = Path(source)
    config = config or load_config(path.parent)
    text = marp_to_framedown(path.read_text(encoding="utf-8"))
    default = path.with_name(f"{path.stem}.framedown.md")
    target = confine(Path(output) if output else default, config.root, base=path.parent)
    errors = [d for d in validate(target, text=text) if d.severity == "error"]
    if errors:
        raise FormatError(errors)
    if target.exists() and not force:
        raise FormatError(
            [
                Diagnostic(
                    code="FD-E013", severity="error", message=f"{target} exists; use --force to replace it"
                )
            ]
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def snapshot(
    video: Video,
    at: list[str | float | int],
    *,
    out_dir: Path | None = None,
    config: Config | None = None,
    lang: str | None = None,
) -> list[Path]:
    video, _ = localize(video, check_lang(video, lang))
    config, timeline = _prepare(video, config, lang)
    times = resolve_times(at, timeline)
    target = confine(out_dir or Path("."), config.root, base=_base_dir(video))
    with tempfile.TemporaryDirectory(prefix="framedown-") as tmp:
        html = _build(video, timeline, config, Path(tmp))
        return take_snapshots(
            html, times, out_dir=target, stem=_stem(video), width=video.width, height=video.height
        )


@dataclass
class _Language:
    """Everything one output language needs before frames are captured."""

    lang: str
    video: Video
    narration: dict[str, NarrationAudio]
    diagnostics: list[Diagnostic]
    timeline: Timeline | None = None
    cues: list[CaptionCue] = field(default_factory=list)


def _languages(
    video: Video,
    langs: Sequence[str],
    config: Config,
    *,
    tts: str | None,
    allow_cloud: bool,
    progress: ProgressCallback | None,
) -> list[_Language]:
    """Localize, synthesize and time every language; apply ``sync: longest`` (REQ-TL-007)."""
    prepared: list[_Language] = []
    for lang in langs:
        local, diagnostics = localize(video, lang)
        if progress and has_narration(local, lang):
            progress(ProgressEvent(stage="audio", frame=0, frames=0, message=lang))
        narration, found = fill_timings(local, _narration(local, config, lang, tts, allow_cloud), lang)
        prepared.append(_Language(lang, local, narration, diagnostics + found))
    for item in prepared:
        item.timeline = plan(item.video, lang=item.lang, narration=item.narration)
    if video.sync == "longest" and len(prepared) > 1:
        durations = {
            scene.id: max(_scene_duration(item, scene.id) for item in prepared) for scene in video.scenes
        }
        for item in prepared:
            item.timeline = plan(item.video, lang=item.lang, narration=item.narration, durations=durations)
    for item in prepared:
        check_limits(_timeline(item), config)
        item.cues = build_cues(_timeline(item).audio, lang=item.lang) if video.captions != "off" else []
        item.diagnostics += cue_findings(item.cues)
    return prepared


def _timeline(item: _Language) -> Timeline:
    if item.timeline is None:  # pragma: no cover - always planned first
        raise RenderError(f"internal: language {item.lang} was not planned")
    return item.timeline


def _scene_duration(item: _Language, scene_id: str) -> float:
    return next(s.duration for s in _timeline(item).scenes if s.id == scene_id)


def plan_languages(
    video: Video,
    langs: Sequence[str],
    *,
    tts: str | None = None,
    allow_cloud: bool = False,
    config: Config | None = None,
) -> dict[str, Timeline]:
    """Timelines of several languages, with narration and ``sync: longest`` applied."""
    config = config or load_config(_base_dir(video))
    for lang in langs:
        check_lang(video, lang)
    items = _languages(video, langs, config, tts=tts, allow_cloud=allow_cloud, progress=None)
    return {item.lang: item.timeline for item in items if item.timeline is not None}


def _capture(
    video: Video,
    timeline: Timeline,
    config: Config,
    target: Path,
    tmp: Path,
    *,
    cues: Sequence[CaptionCue],
    quality: Quality,
    progress: ProgressCallback | None,
    cancel: threading.Event | None,
    workers: int = 1,
) -> None:
    if progress:
        progress(ProgressEvent(stage="compile", frame=0, frames=timeline.frames))
    html = _build(video, timeline, config, tmp, cues)
    if workers > 1 and timeline.frames > 1:
        capture_parallel(
            html,
            target,
            tmp,
            width=video.width,
            height=video.height,
            fps=video.fps,
            frames=timeline.frames,
            workers=workers,
            quality=quality,
            progress=progress,
            cancel=cancel,
        )
        return

    def work() -> None:
        with (
            BrowserSession(video.width, video.height) as session,
            FrameEncoder(
                target, fps=video.fps, width=video.width, height=video.height, quality=quality
            ) as encoder,
        ):
            page = session.open(html)
            capture_frames(
                page,
                range(timeline.frames),
                fps=video.fps,
                write=encoder.write,
                progress=progress,
                cancel=cancel,
                grab=session.grabber(page),
            )
            if progress:
                progress(ProgressEvent(stage="encode", frame=timeline.frames, frames=timeline.frames))

    in_thread(work)


def _soundtrack(item: _Language, config: Config, output: Path) -> Path:
    timeline = _timeline(item)
    music = item.video.music
    resolve = _resolver(item.video, config)
    clips: list[Clip] = []
    for clip in timeline.audio:
        if clip.kind != "video-audio":
            clips.append(clip)
            continue
        path = resolve(clip.src)
        if has_audio(path):
            clips.append(clip.model_copy(update={"src": str(path)}))
    return mix_audio(
        clips,
        duration=timeline.duration,
        output=output,
        music=music,
        music_path=resolve(music.src) if music else None,
    )


def _render_file(
    item: _Language,
    config: Config,
    target: Path,
    captions_base: Path,
    *,
    quality: Quality,
    progress: ProgressCallback | None,
    cancel: threading.Event | None,
    workers: int = 1,
) -> list[Path]:
    timeline = _timeline(item)
    with_audio = bool(timeline.audio or item.video.music) and target.suffix.lower() != ".gif"
    with tempfile.TemporaryDirectory(prefix="framedown-") as tmp:
        silent = Path(tmp) / f"video{target.suffix}" if with_audio else target
        _capture(
            item.video,
            timeline,
            config,
            silent,
            Path(tmp),
            cues=item.cues,
            quality=quality,
            progress=progress,
            cancel=cancel,
            workers=workers,
        )
        if with_audio:
            soundtrack = _soundtrack(item, config, Path(tmp) / "audio.wav")
            mux_audio(silent, soundtrack, target, duration=timeline.duration)
    captions = write_captions(item.cues, captions_base, lang=item.lang) if item.cues else []
    return [target, *captions]


def _e401(video: Video) -> FormatError:
    return FormatError(
        [
            Diagnostic(
                code="FD-E401",
                severity="error",
                message="mode tracks with several languages requires `sync: longest` in the front matter",
                file=video.source_path,
            )
        ]
    )


def check_render(video: Video, langs: Sequence[str] | None, mode: str) -> list[str]:
    """Validate output languages and mode before any work (REQ-I18N-005)."""
    languages = [check_lang(video, x) for x in (langs or [video.lang])]
    errors = check_plugins(video)
    if errors:
        raise FormatError(errors)
    if mode == "tracks" and len(languages) > 1 and video.sync != "longest":
        raise _e401(video)
    return languages


def render(
    video: Video,
    *,
    output: Path | None = None,
    quality: Quality = "final",
    workers: int = 1,
    langs: Sequence[str] | None = None,
    mode: Literal["files", "tracks"] = "files",
    progress: ProgressCallback | None = None,
    cancel: threading.Event | None = None,
    config: Config | None = None,
    lang: str | None = None,
    tts: str | None = None,
    allow_cloud: bool = False,
) -> RenderResult:
    """Render ``video`` and return the written paths (video files, then their subtitles).

    ``langs`` renders several languages: ``mode="files"`` writes ``<stem>.<lang>.<ext>`` each;
    ``mode="tracks"`` one file with an audio and a subtitle stream per language. Narration is
    synthesized with ``tts`` (``--tts`` > front matter ``tts`` > ``[tts] engine``); GIF has no audio.
    """
    languages = check_render(video, langs or [lang or video.lang], mode)
    if quality == "draft":
        width, height = draft_size(video.width, video.height)
        video = Video.model_validate({**video.model_dump(), "width": width, "height": height})
    config = config or load_config(_base_dir(video))
    target = confine(output or Path(f"{_stem(video)}.mp4"), config.root, base=_base_dir(video))
    target.parent.mkdir(parents=True, exist_ok=True)  # confined above, like import and export
    items = _languages(video, languages, config, tts=tts, allow_cloud=allow_cloud, progress=progress)
    outputs: list[Path] = []
    if mode == "tracks" and len(items) > 1:
        outputs = _render_tracks(
            items, config, target, quality=quality, progress=progress, cancel=cancel, workers=workers
        )
    elif len(items) == 1:
        outputs = _render_file(
            items[0],
            config,
            target,
            target,
            quality=quality,
            progress=progress,
            cancel=cancel,
            workers=workers,
        )
    else:
        for item in items:
            path = target.with_name(f"{target.stem}.{item.lang}{target.suffix}")
            outputs += _render_file(
                item, config, path, target, quality=quality, progress=progress, cancel=cancel, workers=workers
            )
    timelines = [item.timeline for item in items if item.timeline is not None]
    if progress:
        frames = timelines[-1].frames
        progress(ProgressEvent(stage="done", frame=frames, frames=frames))
    return RenderResult(
        outputs=outputs,
        duration=max(t.duration for t in timelines),
        frames=max(t.frames for t in timelines),
        diagnostics=[d for item in items for d in item.diagnostics],
    )


def _render_tracks(
    items: list[_Language],
    config: Config,
    target: Path,
    *,
    quality: Quality,
    progress: ProgressCallback | None,
    cancel: threading.Event | None,
    workers: int = 1,
) -> list[Path]:
    """One video (source-language frames) with an audio and a subtitle stream per language."""
    if target.suffix.lower() not in TRACK_SUBTITLES:
        raise FormatError(
            [
                Diagnostic(
                    code="FD-E013",
                    severity="error",
                    message=f"mode tracks writes .mp4 or .mkv, not {target.suffix or target.name!r}",
                )
            ]
        )
    source = next((item for item in items if item.lang == item.video.lang), items[0])
    timeline = _timeline(source)
    captions: list[Path] = []
    with tempfile.TemporaryDirectory(prefix="framedown-") as tmp:
        silent = Path(tmp) / f"video{target.suffix}"
        _capture(
            source.video,
            timeline,
            config,
            silent,
            Path(tmp),
            cues=source.cues,
            quality=quality,
            progress=progress,
            cancel=cancel,
            workers=workers,
        )
        tracks: list[Track] = []
        for item in items:
            files = write_captions(item.cues, target, lang=item.lang) if item.cues else []
            captions += files
            audio = _soundtrack(item, config, Path(tmp) / f"audio.{item.lang}.wav")
            tracks.append(Track(item.lang, audio, files[0] if files else None))
        mux_tracks(silent, tracks, target, duration=timeline.duration)
    return [target, *captions]


__all__ = [
    "RenderResult",
    "check",
    "check_plugins",
    "export",
    "init",
    "list_layouts",
    "list_themes",
    "list_voices",
    "load",
    "loads",
    "plan",
    "plan_json",
    "render",
    "snapshot",
    "translate",
    "tts_preview",
    "validate",
]
