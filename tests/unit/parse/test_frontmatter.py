"""T-102 — front matter (REQ-FMT-001/002/003/017/018, REQ-PARSE-005)."""

import pytest

from framedown.parse.directives import ValueParseError
from framedown.parse.frontmatter import parse_front_matter, parse_size
from framedown.spec import Transition


@pytest.mark.req("REQ-FMT-001")
def test_defaults_when_no_front_matter() -> None:
    fm = parse_front_matter("# Hello\n", file="v.md")
    assert fm.data == {}
    assert fm.body == "# Hello\n"
    assert fm.body_line == 1
    assert fm.diagnostics == []


@pytest.mark.req("REQ-FMT-001")
def test_defaults_reference_keys_parsed() -> None:
    text = (
        "---\nframedown: 1\ntitle: Demo\nlang: es\nsize: 1920x1080\nfps: 30\ntheme: midnight\n"
        "transition: fade 0.6\nduration: 4\n---\n\n# A\n"
    )
    fm = parse_front_matter(text, file="v.md")
    assert fm.diagnostics == []
    assert fm.data == {
        "version": 1,
        "title": "Demo",
        "lang": "es",
        "width": 1920,
        "height": 1080,
        "fps": 30,
        "theme": "midnight",
        "transition": Transition(name="fade", duration=0.6),
        "duration": 4.0,
    }
    assert fm.body_line == 11
    assert fm.body.startswith("\n# A")


@pytest.mark.req("REQ-FMT-001")
def test_defaults_later_phase_keys_are_accepted() -> None:
    text = (
        "---\nvoice: ef_dora\ntts: tone\nmusic: {src: bed.mp3, volume: 0.2}\ncaptions: burn\n"
        "languages: [en, pt]\nvoices: {en: af_heart}\nsync: longest\nseed: 7\nenter: blur\n"
        "style: {accent: '#f0f', font_scale: 1.2}\n---\n# A\n"
    )
    fm = parse_front_matter(text, file=None)
    assert fm.diagnostics == []
    assert fm.data["music"] == {"src": "bed.mp3", "volume": 0.2}
    assert fm.data["captions"] == "burn"
    assert fm.data["languages"] == ["en", "pt"]
    assert fm.data["style"] == {"accent": "#f0f", "font_scale": 1.2}
    assert fm.data["enter"] == "blur"


@pytest.mark.req("REQ-FMT-001")
def test_yaml_boolean_captions_values() -> None:
    assert parse_front_matter("---\ncaptions: off\n---\n", file=None).data["captions"] == "off"
    assert parse_front_matter("---\ncaptions: on\n---\n", file=None).data["captions"] == "on"


@pytest.mark.req("REQ-FMT-002")
def test_unsupported_version_reports_line() -> None:
    fm = parse_front_matter("---\ntitle: x\nframedown: 2\n---\n", file="v.md")
    [diag] = fm.diagnostics
    assert (diag.code, diag.line, diag.file) == ("FD-E002", 3, "v.md")


@pytest.mark.req("REQ-FMT-003")
@pytest.mark.parametrize(
    ("value", "expected"),
    [("16:9", (1920, 1080)), ("9:16", (1080, 1920)), ("1:1", (1080, 1080)), ("1280x720", (1280, 720))],
)
def test_size_values(value: str, expected: tuple[int, int]) -> None:
    assert parse_size(value) == expected


@pytest.mark.req("REQ-FMT-003")
@pytest.mark.parametrize("value", ["4:3", "1281x720", "8x8", "8000x100", "big", "1920 x"])
def test_size_invalid(value: str) -> None:
    with pytest.raises(ValueParseError) as info:
        parse_size(value)
    assert info.value.code == "FD-E003"


@pytest.mark.req("REQ-FMT-003")
def test_size_error_has_line() -> None:
    fm = parse_front_matter("---\nsize: 4:3\n---\n", file=None)
    assert [(d.code, d.line) for d in fm.diagnostics] == [("FD-E003", 2)]


@pytest.mark.req("REQ-PARSE-005")
def test_invalid_yaml_reports_line() -> None:
    fm = parse_front_matter("---\ntitle: ok\nfps: [30\n---\n# A\n", file="v.md")
    [diag] = fm.diagnostics
    assert diag.code == "FD-E001"
    assert diag.line is not None
    assert 3 <= diag.line <= 4


@pytest.mark.req("REQ-PARSE-005")
def test_front_matter_must_be_mapping() -> None:
    fm = parse_front_matter("---\n- a\n- b\n---\n", file=None)
    assert [d.code for d in fm.diagnostics] == ["FD-E001"]


@pytest.mark.req("REQ-FMT-018")
def test_unknown_key_warns_with_suggestion() -> None:
    fm = parse_front_matter("---\ntransiton: fade\n---\n", file=None)
    [diag] = fm.diagnostics
    assert (diag.code, diag.severity, diag.line) == ("FD-W100", "warning", 2)
    assert "transition" in diag.message


@pytest.mark.req("REQ-FMT-017")
def test_invalid_values_report_codes_and_lines() -> None:
    fm = parse_front_matter("---\nfps: 500\ntransition: spin\nenter: bounce\nduration: 0\n---\n", file=None)
    assert sorted((d.code, d.line) for d in fm.diagnostics) == [
        ("FD-E004", 3),
        ("FD-E005", 4),
        ("FD-E013", 2),
        ("FD-E013", 5),
    ]


def test_bom_and_crlf_are_normalized() -> None:
    fm = parse_front_matter("﻿---\r\ntitle: x\r\n---\r\n# A\r\n", file=None)
    assert fm.data == {"title": "x"}
    assert fm.body == "# A\n"


@pytest.mark.req("REQ-FMT-003")
@pytest.mark.parametrize(
    ("value", "expected"), [("16:9", (1920, 1080)), ("9:16", (1080, 1920)), ("1:1", (1080, 1080))]
)
def test_size_unquoted_ratio_is_not_a_sexagesimal_number(value: str, expected: tuple[int, int]) -> None:
    fm = parse_front_matter(f"---\nsize: {value}\n---\n", file=None)
    assert fm.diagnostics == []
    assert (fm.data["width"], fm.data["height"]) == expected
