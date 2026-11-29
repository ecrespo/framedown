"""T-607 — `framedown import marp` (REQ-CLI-011, REQ-EXP-003)."""

import shutil
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

import framedown
from framedown import cli
from framedown.importers.marp import marp_to_framedown

FIXTURE = Path(__file__).parents[1] / "fixtures" / "marp_deck.md"


def _converted() -> str:
    return marp_to_framedown(FIXTURE.read_text(encoding="utf-8"))


@pytest.mark.req("REQ-EXP-003")
def test_front_matter_drops_marp_keys() -> None:
    text = _converted()
    front = yaml.safe_load(text.split("---\n")[1])
    assert front == {"title": "Quarterly review", "size": "16:9", "style": {"background": "#101820"}}


@pytest.mark.req("REQ-EXP-003")
def test_local_directives_and_notes() -> None:
    video = framedown.loads(_converted())
    assert len(video.scenes) == 4
    first, second, third, fourth = video.scenes
    assert first.classes == ["lead"]
    assert first.transition.name == "slide"
    assert first.narration["en"].text == "Welcome everyone. This quarter went well."
    assert second.style.background == "#fff"
    assert second.style.color == "#222"
    assert second.narration["en"].text == "Mention the second launch was late."
    assert [e.kind for e in third.elements] == ["image", "heading"]
    assert third.elements[0].src == "assets/red.png"
    code = fourth.elements[0]
    assert code.kind == "code"
    assert "---\nother: <!-- not a note -->" in code.code.source


@pytest.mark.req("REQ-EXP-003")
def test_output_validates_without_marp_warnings() -> None:
    result = framedown.api.validate("deck.md", text=_converted())
    assert [d.code for d in result if d.code in {"FD-W106", "FD-W100"} or d.severity == "error"] == []


@pytest.mark.req("REQ-CLI-011")
def test_cli_writes_the_converted_file(tmp_path: Path) -> None:
    shutil.copy(FIXTURE, tmp_path / "deck.md")
    (tmp_path / "assets").mkdir()
    shutil.copy(FIXTURE.parent / "assets" / "red.png", tmp_path / "assets" / "red.png")
    runner = CliRunner()
    result = runner.invoke(cli.app, ["import", "marp", str(tmp_path / "deck.md")])
    assert result.exit_code == 0, result.output
    out = tmp_path / "deck.framedown.md"
    assert out.is_file()
    assert str(out) in result.stdout
    assert (
        runner.invoke(cli.app, ["import", "marp", str(tmp_path / "deck.md")]).exit_code == 1
    )  # no silent overwrite
    assert runner.invoke(cli.app, ["import", "marp", str(tmp_path / "deck.md"), "--force"]).exit_code == 0
    assert runner.invoke(cli.app, ["validate", str(out)]).exit_code == 0


@pytest.mark.req("REQ-CLI-011")
def test_cli_output_is_confined(tmp_path: Path) -> None:
    project = tmp_path / "p"
    project.mkdir()
    shutil.copy(FIXTURE, project / "deck.md")
    (project / "framedown.toml").write_text("", encoding="utf-8")
    result = CliRunner().invoke(
        cli.app, ["import", "marp", str(project / "deck.md"), "-o", str(tmp_path / "out.md")]
    )
    assert result.exit_code == 5


def test_unknown_marp_theme_is_dropped_but_framedown_theme_kept() -> None:
    assert "theme" not in _converted()
    kept = marp_to_framedown("---\nmarp: true\ntheme: midnight\n---\n# A\n")
    assert yaml.safe_load(kept.split("---\n")[1]) == {"theme": "midnight"}


@pytest.mark.req("REQ-EXP-005")
def test_slides_with_notes_last_as_long_as_their_narration() -> None:
    video = framedown.loads(_converted())
    assert [scene.duration for scene in video.scenes] == ["auto", "auto", 5.0, 5.0]
