"""T-104 — directive comments, transitions and enter effects (REQ-FMT-005/006/007)."""

import pytest

from framedown.parse.directives import (
    ValueParseError,
    parse_directives,
    parse_enter,
    parse_transition,
)
from framedown.spec import Transition


@pytest.mark.req("REQ-FMT-006")
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("fade", Transition(name="fade", duration=0.5)),
        ("wipe 0.8", Transition(name="wipe", duration=0.8)),
        ("  slide   1.25 ", Transition(name="slide", duration=1.25)),
        ("zoom 0.7", Transition(name="zoom", duration=0.7)),
        ("cut", Transition(name="cut", duration=0.0)),
        ("cut 2", Transition(name="cut", duration=0.0)),
    ],
)
def test_transition_grammar(text: str, expected: Transition) -> None:
    assert parse_transition(text) == expected


@pytest.mark.req("REQ-FMT-006")
@pytest.mark.parametrize("text", ["spin", "fade 0", "fade -1", "fade abc", "fade 1 2", ""])
def test_transition_invalid(text: str) -> None:
    with pytest.raises(ValueParseError) as info:
        parse_transition(text)
    assert info.value.code == "FD-E004"


@pytest.mark.req("REQ-FMT-007")
@pytest.mark.parametrize("name", ["rise", "blur", "zoom", "wipe", "none"])
def test_enter_valid(name: str) -> None:
    assert parse_enter(name) == name


@pytest.mark.req("REQ-FMT-007")
def test_enter_invalid() -> None:
    with pytest.raises(ValueParseError) as info:
        parse_enter("bounce")
    assert info.value.code == "FD-E005"


@pytest.mark.req("REQ-FMT-005")
def test_directive_comment_parsed() -> None:
    lines = ["<!-- layout: stat, duration: auto, transition: wipe 0.8, enter: blur, bg: #111 -->"]
    result = parse_directives(lines, first_line=10, file="v.md")
    assert result is not None
    assert result.values["layout"] == "stat"
    assert result.values["duration"] == "auto"
    assert result.values["transition"] == Transition(name="wipe", duration=0.8)
    assert result.values["enter"] == "blur"
    assert result.style == {"background": "#111"}
    assert result.consumed == 1
    assert result.diagnostics == []


@pytest.mark.req("REQ-FMT-005")
def test_directive_values_with_commas_inside_parentheses() -> None:
    lines = ["<!-- bg: linear-gradient(90deg, #000, #333), duration: 4 -->"]
    result = parse_directives(lines, first_line=1, file=None)
    assert result is not None
    assert result.style["background"] == "linear-gradient(90deg, #000, #333)"
    assert result.values["duration"] == 4.0


@pytest.mark.req("REQ-FMT-005")
def test_directive_multiline_comment() -> None:
    lines = ["<!--", "layout: list,", "duration: 3", "-->", "# Title"]
    result = parse_directives(lines, first_line=5, file=None)
    assert result is not None
    assert result.values == {"layout": "list", "duration": 3.0}
    assert result.consumed == 4


@pytest.mark.req("REQ-FMT-005")
def test_directive_unknown_key_warns_with_line() -> None:
    result = parse_directives(["<!-- layout: title, sparkle: yes -->"], first_line=12, file="v.md")
    assert result is not None
    assert result.extra == {"sparkle": "yes"}
    [diag] = result.diagnostics
    assert (diag.code, diag.severity, diag.line) == ("FD-W101", "warning", 12)


def test_marp_local_directive_warns() -> None:
    result = parse_directives(["<!-- _class: lead -->"], first_line=3, file=None)
    assert result is not None
    assert [d.code for d in result.diagnostics] == ["FD-W106"]


@pytest.mark.req("REQ-FMT-006")
def test_directive_invalid_values_are_errors() -> None:
    result = parse_directives(
        ["<!-- transition: spin, enter: bounce, duration: -2, id: Bad_Id, oops -->"], first_line=4, file=None
    )
    assert result is not None
    codes = sorted(d.code for d in result.diagnostics)
    assert codes == ["FD-E004", "FD-E005", "FD-E013", "FD-E013", "FD-E014"]
    assert all(d.line == 4 for d in result.diagnostics)


def test_plain_comment_is_not_a_directive() -> None:
    assert parse_directives(["<!-- just a note -->"], first_line=1, file=None) is None
    assert parse_directives(["# Title"], first_line=1, file=None) is None
