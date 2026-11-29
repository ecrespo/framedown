"""Code is shown exactly as typed: no font ligatures such as `<!--` or `-->` (REQ-LAY-002)."""

from pathlib import Path

import pytest
from playwright.sync_api import Browser

from framedown.compile import compile_html
from framedown.parse.loader import loads
from framedown.timeline import build_timeline
from tests.helpers.browser import open_html

W, H = 640, 360


@pytest.mark.req("REQ-LAY-002")
def test_code_blocks_disable_ligatures(browser: Browser, tmp_path: Path) -> None:
    video = loads(
        f"---\nsize: {W}x{H}\n---\n<!-- layout: code, duration: 3 -->\n```markdown\n<!-- note -->\n```\n"
    )
    timeline, _ = build_timeline(video)
    with open_html(browser, compile_html(video, timeline).html, tmp_path, W, H) as page:
        page.evaluate("t => window.__fd.seek(t)", 1.0)
        value = page.evaluate(
            "() => getComputedStyle(document.querySelector('.fd-code')).fontVariantLigatures"
        )
    assert value == "none"
