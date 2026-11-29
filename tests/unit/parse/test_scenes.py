"""T-103 — scene splitting (REQ-FMT-004)."""

from pathlib import Path

import pytest

from framedown.parse.scenes import split_scenes

FIXTURE = Path(__file__).parents[2] / "fixtures" / "reference_demo.md"


@pytest.mark.req("REQ-FMT-004")
def test_split_on_separator_lines_with_line_numbers() -> None:
    body = "# A\n\n---\n\n# B\ntext\n---   \n# C"
    scenes = split_scenes(body, start_line=5)
    assert [s.text.strip() for s in scenes] == ["# A", "# B\ntext", "# C"]
    assert [s.line for s in scenes] == [5, 8, 12]


@pytest.mark.req("REQ-FMT-004")
def test_separator_inside_fence_does_not_split() -> None:
    body = "```markdown\n---\ntitle: x\n---\n```\n---\n~~~~\n---\n~~~~\n"
    scenes = split_scenes(body, start_line=1)
    assert len(scenes) == 2
    assert "title: x" in scenes[0].text


@pytest.mark.req("REQ-FMT-004")
def test_empty_scenes_are_skipped() -> None:
    assert [s.text.strip() for s in split_scenes("# A\n---\n\n---\n# B", start_line=1)] == ["# A", "# B"]


@pytest.mark.req("REQ-FMT-004")
def test_reference_fixture_has_six_scenes() -> None:
    text = FIXTURE.read_text()
    body = text.split("---\n", 2)[2]  # drop front matter
    assert len(split_scenes(body, start_line=11)) == 6
