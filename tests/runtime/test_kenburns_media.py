"""Ken Burns images fill the frame in the full-bleed `media` layout (REQ-FMT-008, API A.5)."""

from pathlib import Path

import pytest
from playwright.sync_api import Browser
from tests.helpers.browser import open_html

from framedown.compile import compile_html
from framedown.parse.loader import loads
from framedown.timeline import build_timeline

W, H = 960, 540
FIXTURES = Path(__file__).parents[1] / "fixtures"


@pytest.mark.req("REQ-FMT-008")
@pytest.mark.parametrize("attrs", ["", "{kenburns=in}"])
def test_media_image_covers_the_frame(browser: Browser, tmp_path: Path, attrs: str) -> None:
    video = loads(
        f"---\nsize: {W}x{H}\n---\n<!-- layout: media, duration: 4 -->\n![A](assets/red.png){attrs}\n",
        base_dir=FIXTURES,
    )
    timeline, _ = build_timeline(video)
    with open_html(browser, compile_html(video, timeline).html, tmp_path, W, H) as page:
        page.evaluate("t => window.__fd.seek(t)", 2.0)
        box = page.evaluate(
            "() => { const r = document.querySelector('.fd-layout-media img').getBoundingClientRect();"
            " return [r.left, r.top, r.right, r.bottom]; }"
        )
    left, top, right, bottom = box
    assert left <= 0, box
    assert top <= 0, box
    assert right >= W, box
    assert bottom >= H, f"image box {box} does not cover {W}x{H}"
