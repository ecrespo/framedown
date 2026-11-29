"""T-206 — `init` and `list` (REQ-CLI-007)."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import framedown
from framedown import cli

runner = CliRunner()


@pytest.mark.req("REQ-CLI-007")
def test_init_creates_a_clean_project(tmp_path: Path) -> None:
    files = framedown.init(tmp_path / "demo")
    assert sorted(p.name for p in files) == ["framedown.toml", "video.md"]
    video = tmp_path / "demo" / "video.md"
    assert framedown.check(video) == []
    assert framedown.load(video).scenes


@pytest.mark.req("REQ-CLI-007")
def test_init_refuses_to_overwrite_without_force(tmp_path: Path) -> None:
    framedown.init(tmp_path)
    (tmp_path / "video.md").write_text("# mine\n", encoding="utf-8")
    result = runner.invoke(cli.app, ["init", str(tmp_path)])
    assert result.exit_code == 1
    assert "--force" in result.stderr
    assert (tmp_path / "video.md").read_text() == "# mine\n"
    forced = runner.invoke(cli.app, ["init", str(tmp_path), "--force"])
    assert forced.exit_code == 0
    assert (tmp_path / "video.md").read_text() != "# mine\n"


@pytest.mark.req("REQ-CLI-007")
def test_init_unknown_template(tmp_path: Path) -> None:
    result = runner.invoke(cli.app, ["init", str(tmp_path), "--template", "nope"])
    assert result.exit_code == 1
    assert "explainer" in result.stderr


@pytest.mark.req("REQ-CLI-007")
def test_list_layouts_themes_voices() -> None:
    layouts = json.loads(runner.invoke(cli.app, ["list", "layouts", "--json"]).stdout)
    names = [entry["name"] for entry in layouts["layouts"]]
    assert {"title", "list", "stat", "bars", "code", "media"} <= set(names)
    assert all(entry["description"] for entry in layouts["layouts"])
    themes = json.loads(runner.invoke(cli.app, ["list", "themes", "--json"]).stdout)
    assert themes["themes"][0]["name"] == "midnight"
    voices = json.loads(runner.invoke(cli.app, ["list", "voices", "--json", "--lang", "es"]).stdout)
    assert voices == {"voices": [{"engine": "tone", "id": "tone", "lang": "es", "gender": "none"}]}
    plain = runner.invoke(cli.app, ["list", "layouts"])
    assert plain.exit_code == 0
    assert "bars" in plain.stdout
    assert runner.invoke(cli.app, ["list", "fonts"]).exit_code == 2
