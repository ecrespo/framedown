"""T-109 — element enter schedule (REQ-TL-005) and effect keyframes (REQ-RT-005/006)."""

import pytest

from framedown.parse.loader import loads
from framedown.timeline import build_timeline, quantize
from framedown.timeline.effects import ENTER_DURATION, STAGGER, enter_keyframes, transition_keyframes


def _timeline(text: str):  # type: ignore[no-untyped-def]
    return build_timeline(loads(text))[0]


@pytest.mark.req("REQ-TL-005")
def test_default_stagger_after_transition_lead() -> None:
    timeline = _timeline("# A\n---\n<!-- transition: fade 0.8 -->\n## K\n# H\ntext\n")
    scene = timeline.scenes[1]
    starts = [round(e.start - scene.start, 4) for e in scene.elements]
    assert starts == [round(quantize(0.4 + k * STAGGER, 30), 4) for k in range(3)]
    assert all(round(e.end - e.start, 4) == ENTER_DURATION for e in scene.elements)


@pytest.mark.req("REQ-TL-005")
def test_first_scene_has_no_lead() -> None:
    scene = _timeline("# A\ntext\n").scenes[0]
    assert scene.elements[0].start == 0.0


@pytest.mark.req("REQ-TL-005")
def test_at_attribute_overrides_schedule() -> None:
    scene = _timeline("# A {at=1.5}\n").scenes[0]
    assert scene.elements[0].start == 1.5


@pytest.mark.req("REQ-TL-005")
def test_enter_animations_end_before_scene_end() -> None:
    scene = _timeline("<!-- duration: 1 -->\n# A {at=0.9}\n").scenes[0]
    assert scene.elements[0].end <= scene.end


@pytest.mark.req("REQ-TL-005")
def test_list_items_are_staggered_individually() -> None:
    timeline = _timeline("# A\n- one\n- two\n- three\n")
    targets = [a.target for a in timeline.animations]
    assert '[data-fd-id="s1-e2-i1"]' in targets
    assert '[data-fd-id="s1-e2-i3"]' in targets
    item_starts = [a.start for a in timeline.animations if "-i" in a.target.split('"')[1]]
    assert item_starts == sorted(item_starts)
    assert len(set(item_starts)) == 3


@pytest.mark.req("REQ-TL-005")
def test_enter_none_and_element_override() -> None:
    timeline = _timeline("<!-- enter: none -->\n# A\n\ntext {enter=blur}\n")
    scene = timeline.scenes[0]
    assert [e.enter for e in scene.elements] == ["none", "blur"]
    assert [a.target for a in timeline.animations] == ['[data-fd-id="s1-e2"]']


@pytest.mark.req("REQ-RT-006")
@pytest.mark.parametrize("name", ["rise", "blur", "zoom", "wipe"])
def test_enter_keyframes_start_hidden_end_visible(name: str) -> None:
    first, last = enter_keyframes(name)
    assert first["opacity"] == 0
    assert last["opacity"] == 1


@pytest.mark.req("REQ-RT-005")
def test_transition_animations_for_incoming_scenes() -> None:
    timeline = _timeline("# A\n---\n<!-- transition: wipe 1 -->\n# B\n---\n<!-- transition: cut -->\n# C\n")
    scene_anims = [a for a in timeline.animations if a.target.startswith("[data-scene")]
    assert [(a.target, a.start, a.duration, a.easing) for a in scene_anims] == [
        ('[data-scene="s2"]', 5.0, 1.0, "linear")
    ]
    assert scene_anims[0].keyframes == transition_keyframes("wipe")
