"""T-601 — code steps on screen (REQ-FMT-013, API A.5.2)."""

from pathlib import Path

import pytest
from playwright.sync_api import Browser

from framedown.compile import compile_html
from framedown.parse.loader import loads
from framedown.timeline import build_timeline
from tests.helpers.browser import open_html

W, H = 640, 360
DOC = (
    f"---\nsize: {W}x{H}\nfps: 30\n---\n<!-- layout: code, duration: 7 -->\n## Steps\n"
    '```python {steps="1-2,4-4"}\na = 1\nb = 2\n\nprint(a + b)\n```\n'
)


@pytest.mark.req("REQ-FMT-013")
def test_active_step_lines_are_highlighted(browser: Browser, tmp_path: Path) -> None:
    video = loads(DOC)
    timeline, _ = build_timeline(video)
    scene = timeline.scenes[0]
    code = next(e for e in scene.elements if e.kind == "code")
    window = (scene.visible_end - code.end) / 2
    with open_html(browser, compile_html(video, timeline).html, tmp_path, W, H) as page:

        def opacities(t: float) -> list[float]:
            page.evaluate("t => window.__fd.seek(t)", t)
            return page.evaluate(
                "() => [...document.querySelectorAll('.fd-line')].map(e => +getComputedStyle(e).opacity)"
            )

        assert opacities(code.end - 0.05) == [1, 1, 1, 1]
        first = opacities(code.end + window / 2)
        assert first[:2] == [1, 1]
        assert first[2] == pytest.approx(0.35)
        assert first[3] == pytest.approx(0.35)
        second = opacities(code.end + 1.5 * window)
        assert second[3] == 1
        assert second[0] == pytest.approx(0.35)
        assert second[1] == pytest.approx(0.35)
