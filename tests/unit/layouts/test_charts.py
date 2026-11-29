"""T-603 — line and donut charts (REQ-LAY-002, REQ-LAY-008)."""

import pytest

from framedown import loads, plan
from framedown.compile import compile_html
from framedown.parse.loader import parse_document
from framedown.plugins import get_layout
from framedown.timeline import build_timeline
from framedown.timeline.effects import LEAD_FACTOR

LINE = "---\nfps: 30\n---\n# A\n---\n<!-- layout: line, duration: 5 -->\n# Users\n| Month | Web | App |\n| --- | --- | --- |\n| Jan | 10 | 4 |\n| Feb | 14 | 9 |\n| Mar | 21 | 15 |\n"
DONUT = "---\nfps: 30\n---\n<!-- layout: donut, duration: 4 -->\n# Share\n| Part | Value |\n| --- | --- |\n| A | 50 |\n| B | 30 |\n| C | 20 |\n"


@pytest.mark.req("REQ-LAY-002")
def test_layouts_are_registered() -> None:
    for name in ("line", "donut"):
        assert get_layout(name).name == name


@pytest.mark.req("REQ-LAY-008")
@pytest.mark.parametrize(
    ("doc", "scene", "marker", "count"), [(LINE, 1, "data-fd-line", 2), (DONUT, 0, "data-fd-arc", 3)]
)
def test_strokes_fully_revealed_1_2_s_after_the_enter_lead(
    doc: str, scene: int, marker: str, count: int
) -> None:
    video = loads(doc)
    timeline, _animations = build_timeline(video)
    html = compile_html(video, timeline).html
    assert html.count(f'{marker}="') == count
    assert 'pathLength="1"' in html
    timing = timeline.scenes[scene]
    lead = LEAD_FACTOR * timing.transition.duration
    strokes = [a for a in compile_animations(video, timeline) if marker in a.target]
    assert len(strokes) == count
    assert min(a.start for a in strokes) == pytest.approx(timing.start + lead, abs=1 / 30)
    assert max(a.start + a.duration for a in strokes) == pytest.approx(timing.start + lead + 1.2, abs=1 / 30)
    assert all(a.keyframes[-1].get("strokeDashoffset") == 0 for a in strokes)


def compile_animations(video, timeline):  # type: ignore[no-untyped-def]
    out = []
    for scene, timing in zip(video.scenes, timeline.scenes, strict=True):
        out += get_layout(scene.layout).animations(scene, timing, video)
    return out


def test_line_values_scale_into_the_box() -> None:
    from framedown.layouts.charts import line_series

    video = loads(LINE)
    series = line_series(video.scenes[1])
    assert [s["name"] for s in series] == ["Web", "App"]
    ys = [y for s in series for _, y in s["points"]]
    assert min(ys) >= 0
    assert max(ys) <= 1000


@pytest.mark.req("REQ-LAY-008")
def test_non_numeric_line_value_fails() -> None:
    bad = LINE.replace("| 15 |", "| many |")
    result = parse_document(bad)
    assert [d.code for d in result.diagnostics if d.severity == "error"] == ["FD-E006"]


def test_plan_reports_layouts() -> None:
    assert [s.layout for s in plan(loads(DONUT)).scenes] == ["donut"]


@pytest.mark.req("REQ-LAY-008")
@pytest.mark.parametrize("value", ["nan", "inf", "-inf"])
def test_non_finite_values_fail(value: str) -> None:
    bad = DONUT.replace("| 30 |", f"| {value} |")
    assert [d.code for d in parse_document(bad).diagnostics if d.severity == "error"] == ["FD-E006"]
