"""T-603 — chart strokes are hidden before the reveal and complete after it (REQ-LAY-008)."""

from pathlib import Path

import pytest
from playwright.sync_api import Browser
from tests.helpers.browser import open_html

from framedown.compile import compile_html
from framedown.parse.loader import loads
from framedown.timeline import build_timeline

W, H = 960, 540


@pytest.mark.req("REQ-LAY-008")
@pytest.mark.parametrize(
    ("layout", "table", "marker"),
    [
        ("line", "| M | V |\n| --- | --- |\n| a | 1 |\n| b | 3 |\n| c | 2 |\n", "data-fd-line"),
        ("donut", "| P | V |\n| --- | --- |\n| a | 2 |\n| b | 1 |\n", "data-fd-arc"),
    ],
)
def test_reveal(browser: Browser, tmp_path: Path, layout: str, table: str, marker: str) -> None:
    video = loads(f"---\nsize: {W}x{H}\n---\n<!-- layout: {layout}, duration: 4 -->\n# Chart\n{table}")
    timeline, _ = build_timeline(video)
    with open_html(browser, compile_html(video, timeline).html, tmp_path, W, H) as page:

        def offsets(t: float) -> list[float]:
            page.evaluate("t => window.__fd.seek(t)", t)
            return page.evaluate(
                f"() => [...document.querySelectorAll('[{marker}]')].map(e => parseFloat(getComputedStyle(e).strokeDashoffset))"
            )

        assert all(o == pytest.approx(1) for o in offsets(0.0))
        assert all(o == pytest.approx(0, abs=1e-3) for o in offsets(1.6))
