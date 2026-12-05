"""Content checks beyond validation (REQ-CHK-*): density, narration rate, files, overflow."""

import re
from pathlib import Path

from framedown import mermaid
from framedown.compile.html import caption_band, scene_has_narration
from framedown.spec.models import Diagnostic, Element, Scene, Timeline, Video

MAX_WORDS = 12
MAX_WORDS_PER_SECOND = 2.5
OVERFLOW_TOLERANCE = 2
_WORD = re.compile(r"\w+(?:['’\-.]\w+)*", re.UNICODE)


def count_words(text: str) -> int:
    return len(_WORD.findall(text))


def _visible_text(element: Element) -> str:
    if element.kind == "code":
        return ""
    if element.kind == "mermaid":  # only the labels are drawn, not the diagram source
        try:
            graph = mermaid.parse(element.text)
        except mermaid.MermaidError:  # reported by validate (FD-E008)
            return ""
        return " ".join([n.text for n in graph.nodes] + [e.label for e in graph.edges])
    if element.items:
        return " ".join(item.text for item in element.items)
    return element.text


def _local(src: str) -> bool:
    return not re.match(r"^[a-z][a-z0-9+.-]*:", src, re.IGNORECASE)


def _missing(video: Video, src: str) -> bool:
    return _local(src) and not (Path(video.base_dir) / src).is_file()


def _scene_findings(video: Video, scene: Scene) -> list[Diagnostic]:
    findings: list[Diagnostic] = []
    words = sum(count_words(_visible_text(e)) for e in scene.elements)
    if words > MAX_WORDS:
        findings.append(
            Diagnostic(
                code="FD-W102",
                severity="warning",
                message=f"{words} on-screen words (keep it to {MAX_WORDS} or fewer)",
                file=video.source_path,
                line=scene.line,
                scene=scene.id,
            )
        )
    if isinstance(scene.duration, int | float):
        limit = MAX_WORDS_PER_SECOND * scene.duration
        for narration in scene.narration.values():
            spoken = count_words(narration.text)
            if spoken > limit:
                findings.append(
                    Diagnostic(
                        code="FD-W103",
                        severity="warning",
                        message=(
                            f"narration [{narration.lang}] has {spoken} words for {scene.duration:g}s "
                            f"(max {limit:g} at {MAX_WORDS_PER_SECOND} words/s); shorten it or use duration: auto"
                        ),
                        file=video.source_path,
                        line=narration.line,
                        scene=scene.id,
                    )
                )
    for element in scene.elements:
        if element.src and _missing(video, element.src):
            findings.append(
                Diagnostic(
                    code="FD-E012",
                    severity="error",
                    message=f"file not found: {element.src}",
                    file=video.source_path,
                    line=element.line,
                    scene=scene.id,
                )
            )
    return findings


def static_findings(video: Video) -> list[Diagnostic]:
    """Rules that need no browser: W102, W103, E012."""
    findings: list[Diagnostic] = []
    if video.music is not None and _missing(video, video.music.src):
        findings.append(
            Diagnostic(
                code="FD-E012",
                severity="error",
                message=f"music file not found: {video.music.src}",
                file=video.source_path,
                line=1,
            )
        )
    for scene in video.scenes:
        findings += _scene_findings(video, scene)
    return findings


OVERFLOW_JS = """([scene, tol, w, h]) => {
  // Horizontal scroll overflow > tol, vertical scroll overflow > max(tol, 0.35em) (tight
  // line-heights let glyphs exceed the line box), or rendered text/box outside the canvas.
  const out = [];
  const stage = document.querySelector('.fd-stage').getBoundingClientRect();
  const outside = (r) => r.width > 0 && r.height > 0 && (r.left < stage.left - tol ||
    r.top < stage.top - tol || r.right > stage.left + w + tol || r.bottom > stage.top + h + tol);
  for (const el of document.querySelectorAll(`[data-scene="${scene}"] [data-fd-id]`)) {
    if (el.classList.contains('fd-kenburns')) {
      if (outside(el.getBoundingClientRect())) out.push(el.dataset.fdId);
      continue;
    }
    const em = parseFloat(getComputedStyle(el).fontSize) || 16;
    const range = document.createRange();
    range.selectNodeContents(el);
    const rects = [el.getBoundingClientRect(), ...range.getClientRects()];
    if (el.scrollWidth - el.clientWidth > tol ||
        el.scrollHeight - el.clientHeight > Math.max(tol, 0.35 * em) ||
        rects.some(outside)) out.push(el.dataset.fdId);
  }
  return out;
}"""

CAPTION_OVERLAP_JS = """([scene, tol, limit]) => {
  const out = [];
  const stageTop = document.querySelector('.fd-stage').getBoundingClientRect().top;
  const crosses = (r) => r.width > 0 && r.height > 0 && (r.bottom - stageTop) > limit + tol;
  for (const el of document.querySelectorAll(`[data-scene="${scene}"] [data-fd-id]`)) {
    if (el.matches('.fd-image, .fd-video, .fd-kenburns')) continue;
    const range = document.createRange();
    range.selectNodeContents(el);
    const rects = [el.getBoundingClientRect(), ...range.getClientRects()];
    for (const child of el.querySelectorAll('*')) rects.push(child.getBoundingClientRect());
    if (rects.some(crosses)) out.push(el.dataset.fdId);
  }
  return out;
}"""


def _element_line(scene: Scene, element_id: str) -> int:
    for element in scene.elements:
        if element.id == element_id:
            return element.line
        for item in element.items:
            if item.id == element_id:
                return item.line
    return scene.line


def _is_media_element(scene: Scene, element_id: str) -> bool:
    return any(e.id == element_id and e.kind in ("image", "video") for e in scene.elements)


def _scene_overflow(page: object, video: Video, scene: Scene) -> list[Diagnostic]:
    ids = page.evaluate(OVERFLOW_JS, [scene.id, OVERFLOW_TOLERANCE, video.width, video.height])  # type: ignore[attr-defined]
    return [
        Diagnostic(
            code="FD-W104",
            severity="warning",
            message=f"element {element_id} overflows the canvas at the end of the scene",
            file=video.source_path,
            line=_element_line(scene, element_id),
            scene=scene.id,
        )
        for element_id in ids
    ]


def _scene_caption_overlap(page: object, video: Video, scene: Scene, limit: int) -> list[Diagnostic]:
    ids = page.evaluate(CAPTION_OVERLAP_JS, [scene.id, OVERFLOW_TOLERANCE, limit])  # type: ignore[attr-defined]
    return [
        Diagnostic(
            code="FD-W107",
            severity="warning",
            message=f"element {element_id} intersects the burned caption band at the end of the scene",
            file=video.source_path,
            line=_element_line(scene, element_id),
            scene=scene.id,
        )
        for element_id in ids
        if not _is_media_element(scene, element_id)
    ]


def overflow_findings(video: Video, timeline: Timeline, html_path: Path) -> list[Diagnostic]:
    """W104: content larger than its box or outside the canvas at the end of each scene."""
    from framedown.render import BrowserSession, in_thread, seek  # noqa: PLC0415 - browser only here

    def work() -> list[Diagnostic]:
        findings: list[Diagnostic] = []
        with BrowserSession(video.width, video.height) as session:
            page = session.open(html_path)
            for scene, timing in zip(video.scenes, timeline.scenes, strict=True):
                seek(page, max(timing.start, timing.end - 1 / timeline.fps))
                findings += _scene_overflow(page, video, scene)
        return findings

    return in_thread(work)


def caption_findings(video: Video, timeline: Timeline, html_path: Path) -> list[Diagnostic]:
    """W107: content intersecting the burned caption band at the end of narrated scenes (REQ-CHK-006)."""
    if video.captions != "burn":
        return []
    lang = timeline.lang or video.lang
    narrated = [
        (scene, timing)
        for scene, timing in zip(video.scenes, timeline.scenes, strict=True)
        if scene_has_narration(scene, lang, video.lang)
    ]
    if not narrated:
        return []
    from framedown.render import BrowserSession, in_thread, seek  # noqa: PLC0415 - browser only here

    limit = video.height - caption_band(video.height)

    def work() -> list[Diagnostic]:
        findings: list[Diagnostic] = []
        with BrowserSession(video.width, video.height) as session:
            page = session.open(html_path)
            for scene, timing in narrated:
                seek(page, max(timing.start, timing.end - 1 / timeline.fps))
                findings += _scene_caption_overlap(page, video, scene, limit)
        return findings

    return in_thread(work)


def render_findings(video: Video, timeline: Timeline, html_path: Path) -> list[Diagnostic]:
    """Browser checks (FD-W104 and FD-W107) run together in a single Chromium session."""
    from framedown.render import BrowserSession, in_thread, seek  # noqa: PLC0415 - browser only here

    lang = timeline.lang or video.lang
    check_captions = video.captions == "burn"
    limit = video.height - caption_band(video.height) if check_captions else 0

    def work() -> list[Diagnostic]:
        findings: list[Diagnostic] = []
        with BrowserSession(video.width, video.height) as session:
            page = session.open(html_path)
            for scene, timing in zip(video.scenes, timeline.scenes, strict=True):
                seek(page, max(timing.start, timing.end - 1 / timeline.fps))
                findings += _scene_overflow(page, video, scene)
                if check_captions and scene_has_narration(scene, lang, video.lang):
                    findings += _scene_caption_overlap(page, video, scene, limit)
        return findings

    return in_thread(work)


__all__ = ["caption_findings", "count_words", "overflow_findings", "render_findings", "static_findings"]
