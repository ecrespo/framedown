"""T-606 — Ken Burns on images (API A.5.3)."""

import re

import pytest

from framedown.compile import compile_html
from framedown.parse.loader import loads, parse_document
from framedown.timeline import build_timeline

DOC = "---\nfps: 30\n---\n<!-- layout: media, duration: 4 -->\n# Photo\n![p](data:image/png;base64,iVBORw0KGgo=){{{attrs}}}\n"


def _kb(attrs: str):  # type: ignore[no-untyped-def]
    video = loads(DOC.format(attrs=attrs))
    timeline, _ = build_timeline(video)
    return video, timeline, [a for a in timeline.animations if "data-fd-kenburns" in a.target]


@pytest.mark.req("REQ-FMT-008")
@pytest.mark.parametrize(
    ("attrs", "first", "last"),
    [
        ("kenburns", "scale(1)", "scale(1.15)"),
        ("kenburns=in", "scale(1)", "scale(1.15)"),
        ("kenburns=out", "scale(1.15)", "scale(1)"),
        ("kenburns=left", "scale(1.15) translateX(5%)", "scale(1.15) translateX(-5%)"),
        ("kenburns=right", "scale(1.15) translateX(-5%)", "scale(1.15) translateX(5%)"),
    ],
)
def test_kenburns_spans_the_visible_scene(attrs: str, first: str, last: str) -> None:
    _, timeline, [anim] = _kb(attrs)
    scene = timeline.scenes[0]
    assert anim.keyframes[0]["transform"] == first
    assert anim.keyframes[-1]["transform"] == last
    assert anim.start == scene.start
    assert anim.start + anim.duration == pytest.approx(scene.visible_end)
    assert anim.easing == "linear"


def test_wrapper_carries_the_enter_and_img_the_motion() -> None:
    video, timeline, _ = _kb("kenburns")
    html = compile_html(video, timeline).html
    element_id = video.scenes[0].elements[1].id
    assert re.search(
        rf'<div class="fd-kenburns[^"]*" data-fd-id="{element_id}">\s*<img [^>]*data-fd-kenburns="{element_id}"',
        html,
    )


def test_no_kenburns_no_wrapper() -> None:
    video, timeline, anims = _kb("fit=cover")
    assert anims == []
    assert "fd-kenburns" not in compile_html(video, timeline).html.split("</style>")[-1]


def test_invalid_value_fails() -> None:
    result = parse_document(DOC.format(attrs="kenburns=spin"))
    assert [d.code for d in result.diagnostics if d.severity == "error"] == ["FD-E013"]
