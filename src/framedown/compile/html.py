"""Compile a Video + Timeline into a self-contained HTML page (technical design §3.4)."""

import base64
import contextlib
import json
import math
import mimetypes
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from html import escape as html_escape
from pathlib import Path, PurePosixPath
from typing import Any

from framedown.captions.cues import MAX_LINES
from framedown.compile.sanitize import css_value, strip_scripts
from framedown.layouts.base import render_scene
from framedown.media.video import extract_frames
from framedown.plugins import get_layout, get_theme
from framedown.runtime import runtime_source
from framedown.spec.errors import FormatError
from framedown.spec.models import (
    AnimationSpec,
    CaptionCue,
    Diagnostic,
    Element,
    Scene,
    Style,
    Timeline,
    Video,
)

BASE_REM_DIVISOR = 54
CAPTION_BOTTOM = 0.06  # fraction of frame height from bottom edge to box
CAPTION_FONT = 0.042  # font size as fraction of frame height
CAPTION_LINE = 1.3  # line height in em
CAPTION_PAD = 0.25  # vertical padding per side in em
CAPTION_GAP = 0.02  # clear space between content and caption box
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif"}
_STYLE_VARS = {
    "color": "--fd-fg",
    "accent": "--fd-accent",
    "font": "--fd-font",
    "code_font": "--fd-code-font",
}


@dataclass
class CompileResult:
    html: str
    diagnostics: list[Diagnostic] = field(default_factory=list)


def data_url(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def _fmt(value: float) -> str:
    return f"{value:.3f}".rstrip("0").rstrip(".")


def caption_band(height: int) -> int:
    """Height in px of the reserved burned-caption band (REQ-CAP-005, REQ-CAP-008)."""
    fraction = (
        CAPTION_BOTTOM
        + MAX_LINES * CAPTION_LINE * CAPTION_FONT
        + 2 * CAPTION_PAD * CAPTION_FONT
        + CAPTION_GAP
    )
    return math.ceil(height * fraction)


def scene_has_narration(scene: Scene, lang: str, source_lang: str) -> bool:
    """Whether ``scene`` has spoken narration in ``lang`` (with source-language fallback)."""
    narration = scene.narration.get(lang) or scene.narration.get(source_lang)
    return narration is not None and bool(narration.text.strip())


class _Compiler:
    def __init__(
        self,
        video: Video,
        timeline: Timeline,
        resolve: Callable[[str], Path] | None,
        *,
        host: str | None = None,
        captions: Sequence[CaptionCue] = (),
        cache_dir: Path | None = None,
    ) -> None:
        self.cache_dir = cache_dir
        self.host = host
        self.captions = list(captions)
        self.video = video
        self.timeline = timeline
        self.base = Path(video.base_dir)
        self.resolve = resolve or (lambda src: self.base / src)
        self.diagnostics: list[Diagnostic] = []
        self.errors: list[Diagnostic] = []
        self.theme = get_theme(video.theme)
        self._cache: dict[str, str] = {}

    def asset(self, src: str) -> str:
        if src.startswith("data:"):
            return src
        if src not in self._cache:
            path = self.resolve(src)
            if not path.is_file():
                self.errors.append(
                    Diagnostic(
                        code="FD-E012",
                        severity="error",
                        message=f"file not found: {src}",
                        file=self.video.source_path,
                    )
                )
                self._cache[src] = ""
            else:
                self._cache[src] = data_url(path)
        return self._cache[src]

    def frames(self, element: Element) -> str:
        """``data-fd-frames`` JSON of a video element: its pre-extracted frames (REQ-RND-008)."""
        src = element.src or ""
        path = self.resolve(src)
        if not path.is_file():
            self.asset(src)  # records FD-E012
            return ""
        timing = next(
            (t for scene in self.timeline.scenes for t in scene.elements if t.id == element.id), None
        )
        scene = next((s for s in self.timeline.scenes if any(t.id == element.id for t in s.elements)), None)
        start = timing.start if timing else 0.0
        available = (scene.visible_end - start) if scene else self.timeline.duration
        duration = min(float(element.attrs.get("duration", available)), available)
        fps = self.video.fps
        with contextlib.ExitStack() as stack:
            cache = self.cache_dir or Path(
                stack.enter_context(tempfile.TemporaryDirectory(prefix="framedown-frames-"))
            )
            frames = extract_frames(
                path,
                start=float(element.attrs.get("start", 0)),
                duration=max(duration, 1 / fps),
                fps=fps,
                width=self.video.width,
                cache_dir=cache,
            )
            srcs = [data_url(f) for f in frames]
        spec = {
            "start": round(start, 6),
            "fps": fps,
            "srcs": srcs,
            "loop": element.attrs.get("loop") == "true",
        }
        return json.dumps(spec, separators=(",", ":"))

    def font_css(self) -> str:
        faces = []
        for font in self.theme.fonts():
            faces.append(
                f'@font-face {{ font-family: "{font.family}"; font-weight: {font.weight}; '
                f"font-style: {font.style}; font-display: block; src: url({data_url(font.path)}); }}"
            )
        return "\n".join(faces)

    def style_decls(self, style: Style) -> list[str]:
        decls: list[str] = []
        if style.background:
            value = css_value(style.background)
            if PurePosixPath(value).suffix.lower() in IMAGE_EXTENSIONS:
                decls += [f"--fd-bg-image: url({self.asset(value)})", "background-size: cover"]
            elif "gradient(" in value:
                decls.append(f"--fd-bg-image: {value}")
            else:
                decls += [f"--fd-bg: {value}", "--fd-bg-image: none"]
        for key, var in _STYLE_VARS.items():
            raw = getattr(style, key)
            if raw:
                decls.append(f"{var}: {css_value(raw)}")
        return decls

    def override_css(self) -> str:
        rules = []
        root = self.style_decls(self.video.style)
        if root:
            rules.append(":root { " + "; ".join(root) + "; }")
        for scene in self.video.scenes:
            decls = self.style_decls(scene.style)
            if decls:
                rules.append(f'[data-scene="{scene.id}"] {{ ' + "; ".join(decls) + "; }")
        return "\n".join(rules)

    def base_css(self) -> str:
        width, height = self.video.width, self.video.height
        rem = min(width, height) / BASE_REM_DIVISOR * (self.video.style.font_scale or 1.0)
        return (
            f"html, body {{ margin: 0; padding: 0; width: {width}px; height: {height}px; overflow: hidden; "
            f"background: #000; }}\n"
            f"html {{ font-size: {_fmt(rem)}px; -webkit-font-smoothing: antialiased; }}\n"
            f".fd-stage {{ position: relative; width: {width}px; height: {height}px; overflow: hidden; }}\n"
            ".fd-scene { position: absolute; inset: 0; overflow: hidden; visibility: hidden; }\n"
            f".fd-captions {{ position: absolute; left: 50%; bottom: {_fmt(height * CAPTION_BOTTOM)}px; "
            # max-content: as wide as the cue's longest line (left: 50% would cap it at half the frame)
            f"transform: translateX(-50%); width: max-content; max-width: 84%; z-index: 10000; "
            f"visibility: hidden; "
            f"padding: {_fmt(CAPTION_PAD)}em 0.7em; border-radius: 0.3em; background: rgba(0, 0, 0, 0.72); color: #fff; "
            f"font: 600 {_fmt(height * CAPTION_FONT)}px/{_fmt(CAPTION_LINE)} Inter, system-ui, sans-serif; text-align: center; "
            "white-space: pre-line; }\n"
            "*, *::before, *::after { animation: none !important; transition: none !important; "
            "caret-color: transparent; }"
        )

    def layout_css(self) -> str:
        seen: dict[str, str] = {}
        for name in ["title", *[s.layout for s in self.video.scenes]]:
            if name not in seen:
                seen[name] = get_layout(name).css()
        return "\n".join(css for css in seen.values() if css)

    def scenes_html(self) -> str:
        sections = []
        band = caption_band(self.video.height) if self.video.captions == "burn" else 0
        lang = self.timeline.lang or self.video.lang
        for z, (scene, timing) in enumerate(
            zip(self.video.scenes, self.timeline.scenes, strict=True), start=1
        ):
            inner = render_scene(scene, self.video, self.theme, asset=_Assets(self))
            inner, removed = strip_scripts(inner)
            for _ in range(removed):
                self.diagnostics.append(
                    Diagnostic(
                        code="FD-W105",
                        severity="warning",
                        message="script removed from raw HTML (set allow_scripts to keep it)",
                        file=self.video.source_path,
                        line=scene.line,
                        scene=scene.id,
                    )
                )
            classes = " ".join(["fd-scene", *scene.classes])
            style = f"z-index: {z}"
            if band and scene_has_narration(scene, lang, self.video.lang):
                style += f"; --fd-caption-band: {band}px"
            sections.append(
                f'<section class="{classes}" data-scene="{scene.id}" data-start="{_fmt(timing.start)}" '
                f'data-end="{_fmt(timing.end)}" data-visible-end="{_fmt(timing.visible_end)}" '
                f'style="{style}">\n{inner}\n</section>'
            )
        return "\n".join(sections)

    def timeline_json(self) -> str:
        animations: list[AnimationSpec] = list(self.timeline.animations)
        for scene, timing in zip(self.video.scenes, self.timeline.scenes, strict=True):
            animations += get_layout(scene.layout).animations(scene, timing, self.video)
        payload: dict[str, Any] = {
            "version": 1,
            "fps": self.timeline.fps,
            "duration": self.timeline.duration,
            "frames": self.timeline.frames,
            "width": self.timeline.width,
            "height": self.timeline.height,
            "scenes": [
                {"id": s.id, "start": s.start, "end": s.end, "visible_end": s.visible_end}
                for s in self.timeline.scenes
            ],
            "animations": [a.model_dump() for a in animations],
        }
        if self.host:
            payload["host"] = self.host
        return json.dumps(payload, sort_keys=True, ensure_ascii=False).replace("</", "<\\/")

    def captions_html(self) -> str:
        if self.video.captions != "burn" or not self.captions:
            return ""
        cues = [{"start": c.start, "end": c.end, "text": "\n".join(c.lines)} for c in self.captions]
        payload = html_escape(json.dumps(cues, ensure_ascii=False), quote=True)
        return f'<div class="fd-captions" data-fd-captions="{payload}"></div>'

    def build(self) -> CompileResult:
        scenes = self.scenes_html()
        overrides = self.override_css()
        if self.errors:
            raise FormatError(self.errors)
        title = self.video.title.replace("<", "&lt;").replace(">", "&gt;")
        html = "\n".join(
            [
                "<!doctype html>",
                f'<html lang="{self.timeline.lang or self.video.lang}">',
                "<head>",
                '<meta charset="utf-8">',
                f"<title>{title}</title>",
                f'<style id="fd-fonts">\n{self.font_css()}\n</style>',
                f'<style id="fd-base">\n{self.base_css()}\n</style>',
                f'<style id="fd-theme">\n{self.theme.css()}\n</style>',
                f'<style id="fd-layouts">\n{self.layout_css()}\n</style>',
                f'<style id="fd-overrides">\n{overrides}\n</style>',
                "</head>",
                "<body>",
                '<div class="fd-stage">',
                scenes,
                self.captions_html(),
                "</div>",
                f'<script type="application/json" id="fd-timeline">{self.timeline_json()}</script>',
                f"<script>\n{runtime_source()}</script>",
                "</body>",
                "</html>",
                "",
            ]
        )
        return CompileResult(html=html, diagnostics=self.diagnostics)


class _Assets:
    """Template helper: ``asset(src)`` → data URL; ``asset.frames(element)`` → video frame JSON."""

    def __init__(self, compiler: _Compiler) -> None:
        self._compiler = compiler

    def __call__(self, src: str) -> str:
        return self._compiler.asset(src)

    def frames(self, element: Element) -> str:
        return self._compiler.frames(element)


def compile_html(
    video: Video,
    timeline: Timeline,
    *,
    resolve: Callable[[str], Path] | None = None,
    host: str | None = None,
    captions: Sequence[CaptionCue] = (),
    cache_dir: Path | None = None,
) -> CompileResult:
    """Build the page. ``resolve`` maps a media reference to a file path (security hook);
    ``host`` names an external player that owns scene visibility (``"hyperframes"``);
    ``captions`` are drawn in ``[data-fd-captions]`` when the video sets ``captions: burn``;
    ``cache_dir`` keeps extracted video frames between builds."""
    return _Compiler(video, timeline, resolve, host=host, captions=captions, cache_dir=cache_dir).build()


def write_build(video: Video, timeline: Timeline, out_dir: Path, **kwargs: Any) -> tuple[Path, CompileResult]:
    result = compile_html(video, timeline, **kwargs)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "index.html"
    path.write_text(result.html, encoding="utf-8")
    return path, result
