"""T-101 — spec models: defaults (REQ-FMT-001) and JSON round trip (REQ-PARSE-001)."""

import pytest
from pydantic import ValidationError

from framedown.spec import (
    Diagnostic,
    Element,
    FormatError,
    Scene,
    Transition,
    Video,
)


def _scene(**kw: object) -> Scene:
    base: dict[str, object] = {"id": "s1", "index": 1, "line": 1, "layout": "title"}
    base.update(kw)
    return Scene.model_validate(base)


@pytest.mark.req("REQ-FMT-001")
def test_video_defaults() -> None:
    video = Video(scenes=[_scene()])
    assert (video.version, video.width, video.height, video.fps) == (1, 1920, 1080, 30)
    assert video.theme == "midnight"
    assert video.transition == Transition(name="fade", duration=0.5)
    assert video.duration == 5.0
    assert video.enter == "rise"
    assert video.lang == "en"
    assert video.languages == ["en"]
    assert video.captions == "on"
    assert video.sync == "independent"
    assert video.tts == "auto"
    assert video.music is None
    assert video.seed == 0


@pytest.mark.req("REQ-FMT-001")
def test_languages_always_start_with_source_lang() -> None:
    video = Video(lang="es", languages=["en", "pt"], scenes=[_scene()])
    assert video.languages == ["es", "en", "pt"]


@pytest.mark.req("REQ-FMT-006")
def test_cut_transition_has_zero_duration() -> None:
    assert Transition(name="cut", duration=0.7).duration == 0.0


def test_video_requires_a_scene_and_valid_size() -> None:
    with pytest.raises(ValidationError):
        Video(scenes=[])
    with pytest.raises(ValidationError):
        Video(width=1921, scenes=[_scene()])


@pytest.mark.req("REQ-PARSE-001")
def test_round_trip() -> None:
    element = Element(id="s1-e1", kind="heading", role="headline", line=3, level=1, text="Hi", html="Hi")
    video = Video(title="T", scenes=[_scene(elements=[element], duration="auto")])
    again = Video.model_validate_json(video.model_dump_json())
    assert again == video


def test_format_error_carries_diagnostics() -> None:
    diag = Diagnostic(code="FD-E004", severity="error", message="bad", file="v.md", line=7)
    err = FormatError([diag])
    assert err.diagnostics == [diag]
    assert str(diag) == "v.md:7: error[FD-E004]: bad"
