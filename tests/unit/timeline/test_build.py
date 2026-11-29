"""T-108 — scene timeline (REQ-TL-001/002/003/004/008)."""

from pathlib import Path

import pytest

from framedown.parse.loader import load, loads
from framedown.timeline import build_timeline, quantize

FIXTURE = Path(__file__).parents[2] / "fixtures" / "reference_demo.md"


@pytest.mark.req("REQ-TL-001")
def test_reference_scene_starts_and_total() -> None:
    timeline, diagnostics = build_timeline(load(FIXTURE))
    assert diagnostics == []
    assert [s.start for s in timeline.scenes] == [0.0, 4.0, 9.0, 15.0, 19.0, 24.0]
    assert timeline.duration == 28.0
    assert timeline.frames == 840


@pytest.mark.req("REQ-TL-002")
def test_times_are_quantized_to_frames() -> None:
    timeline, _ = build_timeline(loads("---\nfps: 24\n---\n<!-- duration: 1.01 -->\n# A\n---\n# B\n"))
    first, second = timeline.scenes
    assert first.duration == quantize(1.01, 24) == 24 / 24
    assert (first.start_frame, first.end_frame, second.start_frame) == (0, 24, 24)
    assert timeline.frames == 24 + 120


@pytest.mark.req("REQ-TL-002")
def test_quantize() -> None:
    assert quantize(0.6, 30) == 18 / 30
    assert quantize(1 / 3, 30) == 10 / 30


@pytest.mark.req("REQ-TL-003")
def test_transition_window_and_previous_scene_visibility() -> None:
    timeline, _ = build_timeline(load(FIXTURE))
    second = timeline.scenes[1]
    assert (second.transition.name, second.transition.start, second.transition.end) == ("slide", 4.0, 4.8)
    assert timeline.scenes[0].visible_end == 4.8
    assert timeline.scenes[-1].visible_end == timeline.scenes[-1].end == 28.0


@pytest.mark.req("REQ-TL-008")
def test_first_scene_transition_is_ignored() -> None:
    first = build_timeline(load(FIXTURE))[0].scenes[0]
    assert first.transition.duration == 0.0
    assert first.transition.start == first.transition.end == 0.0


@pytest.mark.req("REQ-TL-004")
def test_transition_clamped_to_shorter_scene() -> None:
    video = loads("<!-- duration: 1 -->\n# A\n---\n<!-- duration: 3, transition: fade 2 -->\n# B\n")
    timeline, diagnostics = build_timeline(video)
    assert timeline.scenes[1].transition.duration == 1.0
    [diag] = diagnostics
    assert (diag.code, diag.scene) == ("FD-W201", "s2")


def test_auto_duration_without_narration_falls_back() -> None:
    timeline, diagnostics = build_timeline(loads("---\nduration: 3\n---\n<!-- duration: auto -->\n# A\n"))
    assert timeline.scenes[0].duration == 3.0
    assert [d.code for d in diagnostics] == ["FD-W202"]
