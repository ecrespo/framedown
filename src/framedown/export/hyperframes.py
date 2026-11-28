"""HyperFrames composition export (REQ-EXP-001).

HyperFrames seeks every Web Animation (``document.getAnimations()``) to the composition time,
so the compiled page is reused: the stage becomes the composition root and every scene a clip.
"""

import re
import shutil
from collections.abc import Callable
from pathlib import Path

from framedown.spec.models import Timeline, Video

COMPOSITION_ID = "framedown"
HOST_CSS = '<style id="fd-hyperframes">.fd-scene { visibility: visible; }</style>'
_SECTION = re.compile(r'<section class="(?P<classes>[^"]*)" data-scene="(?P<id>[^"]+)"')


def _fmt(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".")


def composition_html(page: str, video: Video, timeline: Timeline) -> str:
    root = (
        f'<div class="fd-stage" id="root" data-composition-id="{COMPOSITION_ID}" '
        f'data-width="{video.width}" data-height="{video.height}" '
        f'data-duration="{_fmt(timeline.duration)}" data-fps="{video.fps}">'
    )
    page = page.replace('<div class="fd-stage">', root, 1)
    windows = {s.id: s for s in timeline.scenes}
    order = {s.id: i for i, s in enumerate(timeline.scenes)}

    def clip(match: re.Match[str]) -> str:
        scene = windows[match["id"]]
        track = 1 + order[scene.id] % 2  # neighbours overlap during transitions
        return (
            f'<section class="{match["classes"]} clip" data-scene="{scene.id}" id="{scene.id}" '
            f'data-duration="{_fmt(scene.visible_end - scene.start)}" data-track-index="{track}"'
        )

    page = _SECTION.sub(clip, page)
    return page.replace("</head>", f"{HOST_CSS}\n</head>", 1)


def copy_assets(video: Video, out_dir: Path, resolve: Callable[[str], Path]) -> list[Path]:
    """Copy local media next to the composition (``assets/…``) for editing in HyperFrames Studio."""
    base = Path(video.base_dir).resolve()
    sources = [e.src for s in video.scenes for e in s.elements if e.src]
    if video.music is not None:
        sources.append(video.music.src)
    copied = []
    for src in sources:
        if re.match(r"^[a-z][a-z0-9+.-]*:", src, re.IGNORECASE):
            continue
        path = resolve(src)
        if not path.is_file():
            continue
        try:
            relative = path.relative_to(base)
        except ValueError:
            relative = Path(path.name)
        target = out_dir / (relative if relative.parts[0] == "assets" else Path("assets") / relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        copied.append(target)
    return copied


def write_composition(
    page: str, video: Video, timeline: Timeline, out_dir: Path, resolve: Callable[[str], Path]
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "index.html"
    path.write_text(composition_html(page, video, timeline), encoding="utf-8")
    copy_assets(video, out_dir, resolve)
    return path
