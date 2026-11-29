"""T-106 — loader (REQ-PARSE-001/003, REQ-FMT-012/016/017)."""

from pathlib import Path

import pytest

from framedown.parse.loader import load, loads, parse_document
from framedown.spec import FormatError, Style, Transition, Video

FIXTURE = Path(__file__).parents[2] / "fixtures" / "reference_demo.md"


@pytest.mark.req("REQ-PARSE-001")
def test_reference_fixture_loads() -> None:
    video = load(FIXTURE)
    assert video.title == "Markdown → vídeo con framedown"
    assert (video.width, video.height, video.fps, video.lang) == (1920, 1080, 30, "es")
    assert [s.layout for s in video.scenes] == ["title", "list", "code", "stat", "bars", "title"]
    assert [s.duration for s in video.scenes] == [4.0, 5.0, 6.0, 4.0, 5.0, 4.0]
    assert [s.transition for s in video.scenes] == [
        Transition(name="fade", duration=0.6),
        Transition(name="slide", duration=0.8),
        Transition(name="wipe", duration=0.9),
        Transition(name="zoom", duration=0.7),
        Transition(name="slide", duration=0.8),
        Transition(name="wipe", duration=0.9),
    ]
    assert [s.enter for s in video.scenes] == ["blur", "rise", "rise", "zoom", "rise", "rise"]
    assert video.source_path == str(FIXTURE)
    assert video.base_dir == str(FIXTURE.parent)
    assert Video.model_validate_json(video.model_dump_json()) == video


@pytest.mark.req("REQ-PARSE-001")
def test_reference_code_scene_keeps_inner_separators() -> None:
    code = load(FIXTURE).scenes[2]
    [kicker, block] = code.elements
    assert kicker.role == "kicker"
    assert block.code is not None
    assert block.code.source.count("---") == 3


@pytest.mark.req("REQ-PARSE-003")
def test_ids_default_and_custom() -> None:
    video = loads("# A\n---\n<!-- id: intro -->\n# B {#big}\ntext\n")
    assert [s.id for s in video.scenes] == ["s1", "intro"]
    assert [e.id for e in video.scenes[1].elements] == ["big", "intro-e2"]


@pytest.mark.req("REQ-PARSE-003")
def test_ids_duplicates_are_errors() -> None:
    with pytest.raises(FormatError) as info:
        loads("<!-- id: a -->\n# A\n---\n<!-- id: a -->\n# B {#x}\n\ntext {#x}\n")
    assert sorted(d.code for d in info.value.diagnostics) == ["FD-E009", "FD-E009"]


@pytest.mark.req("REQ-FMT-012")
def test_chart_table_non_numeric_value_reports_row_line() -> None:
    with pytest.raises(FormatError) as info:
        loads("<!-- layout: bars -->\n# T\n\n| a | b |\n|---|---|\n| x | 1 |\n| y | many |\n")
    [diag] = info.value.diagnostics
    assert (diag.code, diag.line, diag.scene) == ("FD-E006", 7, "s1")


@pytest.mark.req("REQ-FMT-012")
def test_chart_table_numbers_accept_decimals_and_percent() -> None:
    video = loads("<!-- layout: bars -->\n| a | b |\n|---|---|\n| x | 1.5 |\n| y | 40% |\n")
    assert video.scenes[0].layout == "bars"


@pytest.mark.req("REQ-FMT-016")
def test_style_overrides_video_and_scene() -> None:
    video = loads("---\nstyle: {accent: '#ff0', font: Georgia}\n---\n<!-- bg: #111, color: white -->\n# A\n")
    assert video.style == Style(accent="#ff0", font="Georgia")
    assert video.scenes[0].style == Style(background="#111", color="white")


@pytest.mark.req("REQ-FMT-017")
def test_errors_have_lines() -> None:
    text = "---\nfps: 0\n---\n# A\n---\n<!-- transition: spin -->\n# B {enter=bounce}\n"
    result = parse_document(text, file="v.md")
    assert result.video is None
    assert sorted((d.code, d.line) for d in result.errors) == [("FD-E004", 6), ("FD-E005", 7), ("FD-E013", 2)]
    assert all(d.file == "v.md" for d in result.diagnostics)


def test_warnings_do_not_block_loading() -> None:
    result = parse_document("---\ntitel: x\n---\n<!-- sparkle: 1 -->\n# A\n", file=None)
    assert result.video is not None
    assert sorted(d.code for d in result.diagnostics) == ["FD-W100", "FD-W101"]


def test_document_without_scenes_is_an_error() -> None:
    with pytest.raises(FormatError) as info:
        loads("---\ntitle: x\n---\n\n")
    assert [d.code for d in info.value.diagnostics] == ["FD-E013"]


def test_narration_languages() -> None:
    video = loads("---\nlang: es\n---\n# A\n\n> [!SAY]\n> Hola.\n\n> [!SAY:en]\n> Hi.\n")
    narration = video.scenes[0].narration
    assert {k: (n.id, n.text) for k, n in narration.items()} == {
        "es": ("s1-say", "Hola."),
        "en": ("s1-say-en", "Hi."),
    }


def test_default_title_is_file_stem(tmp_path: Path) -> None:
    path = tmp_path / "my-video.md"
    path.write_text("# A\n")
    assert load(path).title == "my-video"
