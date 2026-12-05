"""T-602 — the `mermaid` layout draws the flowchart as SVG and reveals nodes in rank order (REQ-LAY-002)."""

from pathlib import Path

import pytest
from playwright.sync_api import Browser

from framedown.compile import compile_html
from framedown.parse.loader import loads
from framedown.plugins import get_layout
from framedown.timeline import build_timeline
from tests.helpers.browser import open_html

W, H = 960, 540
DOC = f"---\nsize: {W}x{H}\n---\n<!-- layout: mermaid, duration: 5 -->\n# Flow\n```mermaid\ngraph LR\nA[Write] --> B[Check] --> C[Render]\n```\n"


@pytest.mark.req("REQ-LAY-002")
def test_nodes_appear_in_rank_order(browser: Browser, tmp_path: Path) -> None:
    assert get_layout("mermaid").name == "mermaid"
    video = loads(DOC)
    timeline, _ = build_timeline(video)
    html = compile_html(video, timeline).html
    assert "<svg" in html
    assert "graph LR" not in html
    with open_html(browser, html, tmp_path, W, H) as page:

        def opacity(t: float) -> list[float]:
            page.evaluate("t => window.__fd.seek(t)", t)
            return page.evaluate(
                "() => [...document.querySelectorAll('[data-fd-node]')].map(e => +getComputedStyle(e).opacity)"
            )

        early = opacity(0.6)
        assert early[0] > early[2]
        assert opacity(4.5) == [1, 1, 1]
        box = page.evaluate(
            "() => { const r = document.querySelector('.fd-mermaid svg').getBoundingClientRect(); return [r.width, r.height]; }"
        )
        assert box[0] > W * 0.4
        assert box[1] > 0


@pytest.mark.req("REQ-CAP-006")
def test_tall_td_mermaid_stays_above_burned_caption_band(browser: Browser, tmp_path: Path) -> None:
    from framedown.compile import caption_band

    doc = (
        f"---\nsize: {W}x{H}\ncaptions: burn\n---\n"
        "<!-- layout: mermaid, duration: 5 -->\n"
        "## Mermaid\n"
        "```mermaid\n"
        "flowchart TD\n"
        "  A([Idea]) --> B[Write video.md]\n"
        "  B --> C{Looks right?}\n"
        "  C -->|yes| D((Render))\n"
        "  C -->|no| E[Snapshot again]\n"
        "```\n"
        "> [!SAY] Nodes appear one after another and stay clear of burned captions.\n"
    )
    video = loads(doc)
    timeline, _ = build_timeline(video)
    html = compile_html(video, timeline).html
    limit = H - caption_band(H)
    with open_html(browser, html, tmp_path, W, H) as page:
        page.evaluate("t => window.__fd.seek(t)", 4.5)
        bottoms = page.evaluate(
            "() => [...document.querySelectorAll('[data-fd-id], [data-fd-node]')]"
            ".map(e => e.getBoundingClientRect().bottom)"
        )
    assert bottoms
    assert max(bottoms) <= limit + 0.5, f"max bottom {max(bottoms)} exceeds caption limit {limit}"
