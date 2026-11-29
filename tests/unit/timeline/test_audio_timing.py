"""T-305 — `duration: auto` and narration placement (REQ-TL-006, REQ-AUD-004)."""

import math
from dataclasses import dataclass, field
from pathlib import Path

import pytest

import framedown
from framedown.spec.models import WordTiming
from framedown.timeline import build_timeline

DOC = (
    "---\nfps: 30\nduration: 4\n---\n<!-- duration: auto -->\n# One\n\n> [!SAY] Hi.\n---\n"
    "<!-- duration: 3 -->\n# Two\n\n> [!SAY] Second.\n---\n<!-- duration: auto -->\n# Three\n"
)


@dataclass
class Audio:
    path: Path
    duration: float
    words: list[WordTiming] = field(default_factory=list)


@pytest.mark.req("REQ-TL-006")
def test_auto_duration_from_narration() -> None:
    video = framedown.loads(DOC)
    narration = {
        "s1": Audio(Path("a.wav"), 2.01, [WordTiming(word="Hi.", start=0.05, end=0.5)]),
        "s2": Audio(Path("b.wav"), 1.0),
    }
    timeline, diagnostics = build_timeline(video, narration=narration)
    s1, s2, s3 = timeline.scenes
    assert s1.duration == math.ceil((2.01 + 0.3 + 0.5) * 30) / 30
    assert s2.duration == 3.0
    assert s3.duration == 4.0
    assert [(d.code, d.scene) for d in diagnostics] == [("FD-W202", "s3")]


@pytest.mark.req("REQ-AUD-004")
def test_narration_clips_start_after_lead() -> None:
    video = framedown.loads(DOC)
    narration = {"s1": Audio(Path("a.wav"), 1.2), "s2": Audio(Path("b.wav"), 1.0)}
    timeline, _ = build_timeline(video, narration=narration)
    clips = {s.id: s.narration for s in timeline.scenes}
    assert clips["s3"] is None
    assert clips["s1"] is not None
    assert clips["s2"] is not None
    assert clips["s1"].start == pytest.approx(timeline.scenes[0].start + 0.3, abs=1 / 48000)
    assert clips["s2"].start == pytest.approx(timeline.scenes[1].start + 0.3, abs=1 / 48000)
    assert (clips["s2"].kind, clips["s2"].src, clips["s2"].duration) == ("narration", "b.wav", 1.0)
    assert [c.kind for c in timeline.audio] == ["narration", "narration"]


@pytest.mark.req("REQ-TL-006")
def test_narrated_auto_scene_without_audio_yet_does_not_warn(tmp_path: Path) -> None:
    """validate/check/plan build the timeline before any speech exists: narration text is enough."""
    findings = framedown.check(tmp_path / "v.md", text=DOC)
    assert [(d.code, d.scene) for d in findings if d.code == "FD-W202"] == [("FD-W202", "s3")]
