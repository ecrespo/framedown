"""T-207 — `framedown skills install` (REQ-SKL-003, REQ-CLI-007)."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from framedown import cli

runner = CliRunner()


@pytest.mark.req("REQ-SKL-003", "REQ-CLI-007")
def test_install_idempotent_and_protects_edits(tmp_path: Path) -> None:
    dest = tmp_path / "skills" / "framedown"
    first = runner.invoke(cli.app, ["skills", "install", "--dest", str(dest)])
    assert first.exit_code == 0, first.stderr
    assert first.stdout.strip() == str(dest)
    assert (dest / "SKILL.md").is_file()
    assert (dest / "references" / "recipes").is_dir()
    stamp = (dest / "SKILL.md").stat().st_mtime_ns
    again = runner.invoke(cli.app, ["skills", "install", "--dest", str(dest)])
    assert again.exit_code == 0
    assert "unchanged" in again.stderr
    assert (dest / "SKILL.md").stat().st_mtime_ns == stamp
    (dest / "SKILL.md").write_text("my edits\n", encoding="utf-8")
    refused = runner.invoke(cli.app, ["skills", "install", "--dest", str(dest)])
    assert refused.exit_code == 1
    assert "--force" in refused.stderr
    assert (dest / "SKILL.md").read_text() == "my edits\n"
    forced = runner.invoke(cli.app, ["skills", "install", "--dest", str(dest), "--force"])
    assert forced.exit_code == 0
    assert (dest / "SKILL.md").read_text() != "my edits\n"


@pytest.mark.req("REQ-SKL-003")
def test_default_destination(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    result = runner.invoke(cli.app, ["skills", "install"])
    assert result.exit_code == 0, result.stderr
    assert (tmp_path / ".claude" / "skills" / "framedown" / "SKILL.md").is_file()
