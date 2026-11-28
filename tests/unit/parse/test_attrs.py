"""T-105 — trailing element attributes (REQ-FMT-008)."""

import pytest

from framedown.parse.attrs import parse_attr_tokens, split_trailing_attrs


@pytest.mark.req("REQ-FMT-008")
def test_heading_attributes_are_stripped() -> None:
    text, attrs = split_trailing_attrs("Title {enter=blur at=1.2}")
    assert text == "Title"
    assert attrs is not None
    assert attrs.values == {"enter": "blur", "at": "1.2"}


@pytest.mark.req("REQ-FMT-008")
def test_classes_ids_flags_and_quotes() -> None:
    attrs = parse_attr_tokens(".big #intro kenburns steps=\"1-3,4-6\" label='a b'")
    assert attrs is not None
    assert attrs.classes == ["big"]
    assert attrs.id == "intro"
    assert attrs.values == {"kenburns": "true", "steps": "1-3,4-6", "label": "a b"}


@pytest.mark.req("REQ-FMT-008")
@pytest.mark.parametrize("text", ["Sets {a, b}", "Code {}", "Just text", "Mixed {x=1, y}"])
def test_non_attribute_braces_are_kept(text: str) -> None:
    assert split_trailing_attrs(text) == (text, None)
