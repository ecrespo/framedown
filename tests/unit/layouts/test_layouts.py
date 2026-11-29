"""T-111 — built-in layouts (REQ-LAY-001/004/007/009)."""

import itertools
import re

import pytest

from framedown.layouts import highlight, render_scene
from framedown.parse.loader import loads
from framedown.plugins import available, get_layout, get_theme
from framedown.spec import FormatError
from framedown.timeline import build_timeline

PHASE1 = ["bars", "code", "list", "media", "stat", "title"]


def _render(text: str) -> str:
    video = loads(text)
    return render_scene(video.scenes[0], video, get_theme("midnight"), asset=lambda src: f"asset:{src}")


@pytest.mark.req("REQ-LAY-001")
def test_phase1_layouts_registered() -> None:
    assert set(PHASE1) <= set(available("framedown.layouts"))


@pytest.mark.req("REQ-LAY-001")
@pytest.mark.parametrize(
    ("layout", "body"),
    [
        ("title", "## Kick\n# Head\nBody text"),
        ("list", "## Kick\n# Head\n- one\n- two"),
        ("stat", "## Kick\n# 30 fps\nBody text"),
        ("bars", "## Kick\n# Head\n\n| a | 1 |\n|---|---|\n| b | 2 |"),
        ("code", "## Kick\n# Head\n```python\nprint(1)\n```"),
        ("media", "## Kick\n# Head\n![](photo.jpg)"),
    ],
)
def test_layout_renders_kicker_headline_body(layout: str, body: str) -> None:
    html = _render(f"<!-- layout: {layout} -->\n{body}\n")
    assert f'data-layout="{layout}"' in html
    assert re.search(r'class="[^"]*fd-kicker[^"]*"[^>]*data-fd-id="s1-e1"', html)
    assert re.search(r'class="[^"]*fd-headline[^"]*"[^>]*data-fd-id="s1-e2"', html)
    assert 'data-fd-id="s1-e3"' in html


@pytest.mark.req("REQ-LAY-001")
def test_list_items_carry_ids() -> None:
    html = _render("# H\n- one\n- **two**\n")
    assert 'data-fd-id="s1-e2-i1"' in html
    assert "<strong>two</strong>" in html


@pytest.mark.req("REQ-LAY-001")
def test_media_uses_asset_resolver() -> None:
    assert 'src="asset:photo.jpg"' in _render("![A](photo.jpg)\n")


@pytest.mark.req("REQ-LAY-004")
def test_unknown_layout_lists_available() -> None:
    with pytest.raises(FormatError) as info:
        get_layout("hexagon")
    [diag] = info.value.diagnostics
    assert diag.code == "FD-E011"
    assert "title" in diag.message


@pytest.mark.req("REQ-LAY-007")
def test_bars_are_proportional_and_grow() -> None:
    video = loads("<!-- layout: bars -->\n# H\n\n| k | v |\n|---|---|\n| a | 2 |\n| b | 4 |\n| c | 1 |\n")
    html = render_scene(video.scenes[0], video, get_theme("midnight"), asset=str)
    assert re.findall(r"--fd-bar: ([0-9.]+)", html) == ["0.5", "1", "0.25"]
    timeline, _ = build_timeline(video)
    layout = get_layout("bars")
    anims = layout.animations(video.scenes[0], timeline.scenes[0], video)
    assert [a.duration for a in anims] == [0.8, 0.8, 0.8]
    starts = [a.start for a in anims]
    assert [round(b - a, 4) for a, b in itertools.pairwise(starts)] == [0.1, 0.1]
    assert anims[0].keyframes[0]["transform"] == "scaleX(0)"
    assert anims[0].keyframes[-1]["transform"] == "scaleX(1)"
    assert all(a.start + a.duration <= timeline.scenes[0].end for a in anims)


@pytest.mark.req("REQ-LAY-009")
def test_code_is_highlighted_per_line_with_theme_colors() -> None:
    theme = get_theme("midnight")
    html = highlight('def f():\n    return "x"\n', "python", theme)
    lines = re.findall(r'<span class="fd-line" data-line="(\d+)">', html)
    assert lines == ["1", "2"]
    assert f"color:{theme.code_style()['Keyword']}" in html
    assert f"color:{theme.code_style()['String']}" in html


@pytest.mark.req("REQ-LAY-009")
def test_unknown_language_falls_back_to_plain_text() -> None:
    html = highlight("a < b\n", "nonexistent-lang", get_theme("midnight"))
    assert "a &lt; b" in html


@pytest.mark.req("REQ-LAY-002")
def test_phase6_layouts_registered() -> None:
    assert {"line", "donut", "mermaid", "quote", "split"} <= set(available("framedown.layouts"))


@pytest.mark.req("REQ-LAY-002")
def test_quote_layout_sets_quote_and_attribution() -> None:
    html = _render("<!-- layout: quote -->\n> Simple things should be simple.\n\n— Alan Kay\n")
    assert 'data-layout="quote"' in html
    assert re.search(
        r'<blockquote class="fd-quote[^"]*"[^>]*>Simple things should be simple\.</blockquote>', html
    )
    assert re.search(r'<p class="fd-attribution[^"]*"[^>]*>— Alan Kay</p>', html)


@pytest.mark.req("REQ-LAY-002")
@pytest.mark.parametrize("reverse", [False, True])
def test_split_layout_puts_text_and_visual_in_columns(reverse: bool) -> None:
    directive = "<!-- layout: split, class: reverse -->" if reverse else "<!-- layout: split -->"
    html = _render(f"{directive}\n## Kick\n# Head\nSome text.\n\n![Chart](chart.png)\n")
    text_col = html.index('class="fd-split-text"')
    visual_col = html.index('class="fd-split-visual"')
    assert text_col < html.index("Some text.") < visual_col < html.index("asset:chart.png")
    assert 'data-layout="split"' in html
