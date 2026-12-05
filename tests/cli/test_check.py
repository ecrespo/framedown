"""T-203 — `framedown check` (REQ-CHK-001, REQ-CLI-007)."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from framedown import cli

runner = CliRunner()


@pytest.mark.req("REQ-CHK-001", "REQ-CLI-007")
def test_check_exit_codes_and_strict(tmp_path: Path) -> None:
    path = tmp_path / "v.md"
    path.write_text("# A\n" + " ".join(["w"] * 20) + "\n", encoding="utf-8")
    assert runner.invoke(cli.app, ["check", str(path)]).exit_code == 0
    strict = runner.invoke(cli.app, ["check", str(path), "--strict"])
    assert strict.exit_code == 1
    assert "warning[FD-W102]" in strict.stderr
    data = json.loads(runner.invoke(cli.app, ["check", str(path), "--json"]).stdout)
    assert data["ok"] is True
    assert data["findings"][0]["code"] == "FD-W102"
    path.write_text("# A\n![](nope.png)\n", encoding="utf-8")
    result = runner.invoke(cli.app, ["check", str(path), "--json"])
    assert result.exit_code == 1
    assert json.loads(result.stdout)["ok"] is False


@pytest.mark.req("REQ-CHK-006")
def test_check_cli_reports_fd_w107(tmp_path: Path) -> None:
    path = tmp_path / "v.md"
    path.write_text(
        "---\nsize: 640x360\ncaptions: burn\n---\n"
        "<style>.fd-html { position: absolute; bottom: 8px; left: 20px; }</style>\n\n"
        "# Hi\n\n"
        "<div>Badge</div>\n\n"
        "> [!SAY] Spoken.\n",
        encoding="utf-8",
    )
    strict = runner.invoke(cli.app, ["check", str(path), "--render", "--strict"])
    assert strict.exit_code == 1
    assert "warning[FD-W107]" in strict.stderr
    data = json.loads(runner.invoke(cli.app, ["check", str(path), "--render", "--json"]).stdout)
    assert any(f["code"] == "FD-W107" for f in data["findings"])
