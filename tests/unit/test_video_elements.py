"""T-605 — video element attributes and audio clips (REQ-FMT-011, API A.5.4)."""

import pytest

from framedown.captions.cues import build_cues
from framedown.parse.loader import loads, parse_document
from framedown.timeline import build_timeline

HEAD = "---\nfps: 10\n---\n<!-- duration: 4 -->\n# Clip\n"


@pytest.mark.req("REQ-FMT-011")
def test_attributes_and_defaults() -> None:
    video = loads(HEAD + "![demo](clip.mp4){start=1.5 duration=2 muted loop}\n")
    element = video.scenes[0].elements[1]
    assert element.kind == "video"
    assert element.attrs == {"start": "1.5", "duration": "2", "muted": "true", "loop": "true"}
    plain = loads(HEAD + "![demo](clip.mov)\n").scenes[0].elements[1]
    assert (plain.kind, plain.attrs) == ("video", {})
    assert loads(HEAD + "![demo](clip.webm)\n").scenes[0].elements[1].kind == "video"


@pytest.mark.req("REQ-FMT-011")
@pytest.mark.parametrize(
    "attrs", ["start=-1", "start=x", "duration=0", "duration=-2", "muted=maybe", "loop=2"]
)
def test_invalid_attributes_fail_with_e013(attrs: str) -> None:
    result = parse_document(HEAD + f"![demo](clip.mp4){{{attrs}}}\n")
    assert [d.code for d in result.diagnostics if d.severity == "error"] == ["FD-E013"]


@pytest.mark.req("REQ-FMT-011")
def test_unmuted_clip_joins_the_soundtrack_but_not_the_captions() -> None:
    video = loads(
        HEAD + "![demo](clip.mp4){start=1 duration=2}\n---\n<!-- duration: 3 -->\n![m](b.mp4){muted}\n"
    )
    timeline, _ = build_timeline(video)
    [clip] = timeline.audio
    element = timeline.scenes[0].elements[1]
    assert (clip.kind, clip.src, clip.offset, clip.duration) == ("video-audio", "clip.mp4", 1.0, 2.0)
    assert clip.start == element.start
    assert build_cues(timeline.audio, lang="en") == []


def test_clip_audio_is_capped_at_the_scene_end() -> None:
    timeline, _ = build_timeline(loads(HEAD + "![demo](clip.mp4)\n"))
    [clip] = timeline.audio
    assert clip.start + clip.duration == pytest.approx(timeline.scenes[0].visible_end)
