"""T-308 — burned captions in the compiled page (REQ-CAP-004)."""

from pathlib import Path

import pytest
from playwright.sync_api import Browser
from tests.helpers.browser import open_html

from framedown.compile import compile_html
from framedown.parse.loader import loads
from framedown.spec.models import CaptionCue
from framedown.timeline import build_timeline

W, H = 640, 360
CUES = [
    CaptionCue(index=1, start=0.5, end=1.5, lines=["First line", "second line"], lang="en"),
    CaptionCue(index=2, start=2.0, end=3.0, lines=['Quotes " and <tags>'], lang="en"),
]


def _html(captions: str) -> str:
    video = loads(f"---\nsize: {W}x{H}\nfps: 30\ncaptions: {captions}\n---\n<!-- duration: 4 -->\n# Hi\n")
    timeline, _ = build_timeline(video)
    return compile_html(video, timeline, captions=CUES).html


@pytest.mark.req("REQ-CAP-004")
def test_active_cue_text_at_each_time(browser: Browser, tmp_path: Path) -> None:
    with open_html(browser, _html("burn"), tmp_path, W, H) as page:

        def text_at(t: float) -> tuple[str, str]:
            page.evaluate("t => window.__fd.seek(t)", t)
            return tuple(
                page.evaluate(
                    "() => { const e = document.querySelector('[data-fd-captions]');"
                    " return [e.innerText, getComputedStyle(e).visibility]; }"
                )
            )  # type: ignore[return-value]

        assert text_at(0.2) == ("", "hidden")
        assert text_at(1.0) == ("First line\nsecond line", "visible")
        assert text_at(1.7) == ("", "hidden")
        assert text_at(2.5) == ('Quotes " and <tags>', "visible")
        assert text_at(0.6)[0] == "First line\nsecond line"  # order independent
        box = page.evaluate(
            "() => document.querySelector('[data-fd-captions]').getBoundingClientRect().bottom"
        )
        assert box <= H


@pytest.mark.req("REQ-CAP-004")
def test_no_box_unless_burn() -> None:
    assert 'class="fd-captions"' not in _html("on")
    assert 'class="fd-captions"' in _html("burn")
