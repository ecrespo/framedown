"""Public Python API (API §D): load, validate, plan, snapshot, render."""

import tempfile
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from importlib.resources import files
from pathlib import Path
from typing import Any, Literal

from framedown.audio.mix import mix_audio, mux_audio
from framedown.audio.narration import CACHE_DIR, NarrationAudio, has_narration, synthesize_narration
from framedown.captions import build_cues, cue_findings, fill_timings, write_captions
from framedown.check import overflow_findings, static_findings
from framedown.compile import compile_html, write_build
from framedown.config import Config, load_config
from framedown.encode import FrameEncoder
from framedown.export import write_composition, write_player
from framedown.i18n.apply import localize
from framedown.i18n.translate import CatalogUpdate, translate_video
from framedown.i18n.translators import select_translator
from framedown.parse.loader import load, loads, parse_document
from framedown.plugins import available, get, get_layout, get_theme
from framedown.render import BrowserSession, ProgressCallback, ProgressEvent, capture_frames, in_thread
from framedown.render.snapshot import resolve_times, take_snapshots
from framedown.security import check_limits, confine
from framedown.spec.errors import FormatError, FramedownError
from framedown.spec.models import CaptionCue, Diagnostic, Timeline, Video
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
    video: Video, *, lang: str | None = None, narration: Mapping[str, NarrationAudio] | None = None
) -> Timeline:
    """Timeline of ``video``; with ``narration`` audio, ``duration: auto`` scenes fit their speech."""
    output_lang = check_lang(video, lang)
    errors = check_plugins(video)
    if errors:
        raise FormatError(errors)
    timeline, _ = build_timeline(video, narration=narration, lang=output_lang)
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


def _build(
    video: Video, timeline: Timeline, config: Config, out_dir: Path, captions: Sequence[CaptionCue] = ()
) -> Path:
    path, _ = write_build(video, timeline, out_dir, resolve=_resolver(video, config), captions=captions)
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
        page = compile_html(video, timeline, resolve=_resolver(video, config)).html
        return write_player(page, target)
    if format == "hyperframes":
        resolve = _resolver(video, config)
        page = compile_html(video, timeline, resolve=resolve, host="hyperframes").html
        return write_composition(page, video, timeline, target, resolve)
    raise FormatError(
        [
            Diagnostic(
                code="FD-E013", severity="error", message=f"export format {format!r} is not available yet"
            )
        ]
    )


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


def render(
    video: Video,
    *,
    output: Path | None = None,
    quality: Quality = "final",
    workers: int = 1,
    progress: ProgressCallback | None = None,
    cancel: threading.Event | None = None,
    config: Config | None = None,
    lang: str | None = None,
    tts: str | None = None,
    allow_cloud: bool = False,
) -> RenderResult:
    """Render ``video`` to a file (MP4 by default) and return the written paths.

    Narration is synthesized with ``tts`` (default: ``[tts] engine`` in framedown.toml, ``auto``)
    and mixed with the music into one audio stream; GIF output has no audio.
    """
    if quality == "draft":
        width, height = draft_size(video.width, video.height)
        video = Video.model_validate({**video.model_dump(), "width": width, "height": height})
    config = config or load_config(_base_dir(video))
    output_lang = check_lang(video, lang)
    video, localized = localize(video, output_lang)
    if progress and has_narration(video, output_lang):
        progress(ProgressEvent(stage="audio", frame=0, frames=0))
    narration, diagnostics = fill_timings(
        video, _narration(video, config, output_lang, tts, allow_cloud), output_lang
    )
    diagnostics = localized + diagnostics
    config, timeline = _prepare(video, config, output_lang, narration)
    cues = build_cues(timeline.audio, lang=output_lang) if video.captions != "off" else []
    diagnostics += cue_findings(cues)
    base = _base_dir(video)
    target = confine(output or Path(f"{_stem(video)}.mp4"), config.root, base=base)
    with_audio = bool(timeline.audio or video.music) and target.suffix.lower() != ".gif"
    with tempfile.TemporaryDirectory(prefix="framedown-") as tmp:
        if progress:
            progress(ProgressEvent(stage="compile", frame=0, frames=timeline.frames))
        html = _build(video, timeline, config, Path(tmp), cues)
        silent = Path(tmp) / f"video{target.suffix}" if with_audio else target

        def work() -> None:
            with (
                BrowserSession(video.width, video.height) as session,
                FrameEncoder(
                    silent, fps=video.fps, width=video.width, height=video.height, quality=quality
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
                )
                if progress:
                    progress(ProgressEvent(stage="encode", frame=timeline.frames, frames=timeline.frames))

        in_thread(work)
        if with_audio:
            music_path = _resolver(video, config)(video.music.src) if video.music else None
            soundtrack = mix_audio(
                timeline.audio,
                duration=timeline.duration,
                output=Path(tmp) / "audio.wav",
                music=video.music,
                music_path=music_path,
            )
            mux_audio(silent, soundtrack, target, duration=timeline.duration)
    outputs = [target, *(write_captions(cues, target, lang=output_lang) if cues else [])]
    if progress:
        progress(ProgressEvent(stage="done", frame=timeline.frames, frames=timeline.frames))
    return RenderResult(
        outputs=outputs, duration=timeline.duration, frames=timeline.frames, diagnostics=diagnostics
    )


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
