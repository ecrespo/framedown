"""Property tests for timeline invariants (REQ-TL-001/002/003/004)."""

import itertools

import pytest
from hypothesis import given
from hypothesis import strategies as st

from framedown.spec import Scene, Transition, Video
from framedown.timeline import build_timeline

scene_spec = st.tuples(
    st.floats(min_value=0.05, max_value=20, allow_nan=False),
    st.sampled_from(["fade", "slide", "wipe", "zoom", "cut"]),
    st.floats(min_value=0.05, max_value=10, allow_nan=False),
)


def _video(specs: list[tuple[float, str, float]], fps: int) -> Video:
    scenes = [
        Scene(
            id=f"s{i}",
            index=i,
            line=i,
            layout="title",
            duration=d,
            transition=Transition.model_validate({"name": n, "duration": t}),
        )
        for i, (d, n, t) in enumerate(specs, start=1)
    ]
    return Video(fps=fps, scenes=scenes)


@pytest.mark.req("REQ-TL-001", "REQ-TL-002", "REQ-TL-003", "REQ-TL-004")
@given(st.lists(scene_spec, min_size=1, max_size=12), st.sampled_from([12, 24, 25, 30, 60]))
def test_timeline_invariants(specs: list[tuple[float, str, float]], fps: int) -> None:
    timeline, _ = build_timeline(_video(specs, fps))
    scenes = timeline.scenes
    assert all(s.duration > 0 for s in scenes)
    assert timeline.frames == sum(s.end_frame - s.start_frame for s in scenes)
    assert timeline.duration == pytest.approx(timeline.frames / fps)
    for s in scenes:
        for t in (s.start, s.end, s.duration, s.transition.start, s.transition.end, s.visible_end):
            assert round(t * fps) == pytest.approx(t * fps, abs=1e-6)
    for prev, cur in itertools.pairwise(scenes):
        assert cur.start_frame == prev.end_frame
        assert cur.transition.duration <= min(prev.duration, cur.duration) + 1e-9
        assert prev.visible_end == pytest.approx(cur.transition.end)
