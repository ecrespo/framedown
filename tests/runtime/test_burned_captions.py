"""T-308 — burned captions in the compiled page (REQ-CAP-004)."""

from pathlib import Path

import pytest
from playwright.sync_api import Browser

from framedown.compile import compile_html
from framedown.parse.loader import loads
from framedown.spec.models import CaptionCue
from framedown.timeline import build_timeline
from tests.helpers.browser import open_html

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


@pytest.mark.req("REQ-CAP-004")
def test_a_full_42_character_line_is_not_wrapped_again(browser: Browser, tmp_path: Path) -> None:
    line = "Copy this file, change the words, and make"
    assert len(line) == 42
    cues = [CaptionCue(index=1, start=0.5, end=1.5, lines=[line, "it yours."], lang="en")]
    video = loads(f"---\nsize: {W}x{H}\nfps: 30\ncaptions: burn\n---\n<!-- duration: 4 -->\n# Hi\n")
    timeline, _ = build_timeline(video)
    with open_html(browser, compile_html(video, timeline, captions=cues).html, tmp_path, W, H) as page:
        page.evaluate("t => window.__fd.seek(t)", 1.0)
        lines = page.evaluate(
            "() => { const e = document.querySelector('[data-fd-captions]');"
            " const s = getComputedStyle(e); return Math.round(e.clientHeight / parseFloat(s.lineHeight)); }"
        )
    assert lines == 2, "the cue's own two lines, not re-wrapped by the browser"


@pytest.mark.req("REQ-CAP-008")
def test_two_line_caption_box_lies_inside_caption_band(browser: Browser, tmp_path: Path) -> None:
    from framedown.compile.html import CAPTION_GAP, caption_band

    bw, bh = 960, 540
    line = "Copy this file, change the words, and make"
    cues = [CaptionCue(index=1, start=0.5, end=2.0, lines=[line, "it yours."], lang="en")]
    video = loads(f"---\nsize: {bw}x{bh}\nfps: 30\ncaptions: burn\n---\n# Hi\n> [!SAY] Hello.\n")
    timeline, _ = build_timeline(video)
    band = caption_band(bh)
    with open_html(browser, compile_html(video, timeline, captions=cues).html, tmp_path, bw, bh) as page:
        page.evaluate("t => window.__fd.seek(t)", 1.0)
        rect = page.evaluate(
            "() => { const r = document.querySelector('[data-fd-captions]').getBoundingClientRect();"
            " return {top: r.top, bottom: r.bottom}; }"
        )
    min_top = bh - band + bh * CAPTION_GAP
    assert rect["top"] >= min_top - 1.0, f"caption top {rect['top']} above band top+gap {min_top}"
    assert rect["bottom"] <= bh


@pytest.mark.req("REQ-CAP-006")
def test_all_builtin_layouts_respect_caption_band(browser: Browser, tmp_path: Path) -> None:
    from framedown.compile import caption_band

    fixtures = Path(__file__).parents[1] / "fixtures"
    bw, bh = 960, 540
    doc = (
        f"---\nsize: {bw}x{bh}\nfps: 30\ncaptions: burn\n---\n"
        "<!-- layout: title, duration: 3 -->\n## Kicker\n# Headline\nSubtitle\n> [!SAY] One.\n---\n"
        "<!-- layout: list, duration: 3 -->\n# List\n- A\n- B\n- C\n> [!SAY] Two.\n---\n"
        "<!-- layout: stat, duration: 3 -->\n# 99%\nFast.\n> [!SAY] Three.\n---\n"
        "<!-- layout: bars, duration: 3 -->\n# Bars\n| K | V |\n|---|---|\n| A | 10 |\n| B | 20 |\n> [!SAY] Four.\n---\n"
        "<!-- layout: code, duration: 3 -->\n# Code\n```python\nx = 1\ny = 2\n```\n> [!SAY] Five.\n---\n"
        "<!-- layout: line, duration: 3 -->\n# Line\n| W | V |\n|---|---|\n| W1 | 12 |\n| W2 | 18 |\n| W3 | 24 |\n> [!SAY] Six.\n---\n"
        "<!-- layout: donut, duration: 3 -->\n# Donut\n| S | P |\n|---|---|\n| A | 60 |\n| B | 30 |\n| C | 10 |\n> [!SAY] Seven.\n---\n"
        "<!-- layout: quote, duration: 3 -->\n> Simple things should be simple.\n\nAlan Kay\n> [!SAY] Eight.\n---\n"
        "<!-- layout: split, duration: 3 -->\n# Split\n- Left\n\n![](assets/red.png)\n> [!SAY] Nine.\n---\n"
        "<!-- layout: media, duration: 3 -->\n# Media title\n![](assets/red.png)\n> [!SAY] Ten.\n---\n"
        "<!-- layout: media, duration: 3 -->\n![](assets/red.png){kenburns=in}\n> [!SAY] Eleven.\n"
    )
    video = loads(doc, base_dir=fixtures)
    timeline, _ = build_timeline(video)
    html = compile_html(video, timeline).html
    limit = bh - caption_band(bh)
    with open_html(browser, html, tmp_path, bw, bh) as page:
        for scene, timing in zip(video.scenes, timeline.scenes, strict=True):
            page.evaluate("t => window.__fd.seek(t)", max(timing.start, timing.end - 1 / timeline.fps))
            if scene.layout == "media":
                media_rect = page.evaluate(
                    's => { const m = document.querySelector(`[data-scene="${s}"] .fd-image, '
                    '[data-scene="${s}"] .fd-kenburns`); const r = m.getBoundingClientRect();'
                    " return {w: r.width, h: r.height}; }",
                    scene.id,
                )
                assert media_rect["w"] >= bw - 0.5
                assert media_rect["h"] >= bh - 0.5
                text_bottoms = page.evaluate(
                    's => [...document.querySelectorAll(`[data-scene="${s}"] .fd-media-caption [data-fd-id]`)]'
                    ".map(e => e.getBoundingClientRect().bottom)",
                    scene.id,
                )
                assert all(b <= limit + 0.5 for b in text_bottoms), (scene.id, text_bottoms, limit)
            else:
                bottoms = page.evaluate(
                    "s => [...document.querySelectorAll("
                    '`[data-scene="${s}"] [data-fd-id], [data-scene="${s}"] [data-fd-node], '
                    '[data-scene="${s}"] .fd-axis-label, [data-scene="${s}"] .fd-legend`'
                    ")].map(e => e.getBoundingClientRect().bottom)",
                    scene.id,
                )
                assert bottoms, scene.id
                assert max(bottoms) <= limit + 0.5, (scene.id, scene.layout, max(bottoms), limit)
