"""Content checks beyond validation (REQ-CHK-*): density, narration rate, files, overflow."""

import re
from pathlib import Path

from framedown import mermaid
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


def overflow_findings(video: Video, timeline: Timeline, html_path: Path) -> list[Diagnostic]:
    """W104: content larger than its box or outside the canvas at the end of each scene."""
    from framedown.render import BrowserSession, in_thread, seek  # noqa: PLC0415 - browser only here

    def work() -> list[Diagnostic]:
        findings: list[Diagnostic] = []
        with BrowserSession(video.width, video.height) as session:
            page = session.open(html_path)
            for scene, timing in zip(video.scenes, timeline.scenes, strict=True):
                seek(page, max(timing.start, timing.end - 1 / timeline.fps))
                ids = page.evaluate(OVERFLOW_JS, [scene.id, OVERFLOW_TOLERANCE, video.width, video.height])
                for element_id in ids:
                    findings.append(
                        Diagnostic(
                            code="FD-W104",
                            severity="warning",
                            message=f"element {element_id} overflows the canvas at the end of the scene",
                            file=video.source_path,
                            line=next((e.line for e in scene.elements if e.id == element_id), scene.line),
                            scene=scene.id,
                        )
                    )
        return findings

    return in_thread(work)


__all__ = ["count_words", "overflow_findings", "static_findings"]
