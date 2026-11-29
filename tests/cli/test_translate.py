"""T-403 — `framedown translate --to` (REQ-CLI-009)."""

import json
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from framedown import cli

runner = CliRunner()
SCRIPT = (
    "import json,sys; r=json.load(sys.stdin); print(json.dumps({'texts': [t[::-1] for t in r['texts']]}))\n"
)


@pytest.mark.req("REQ-CLI-009")
def test_translate_command(tmp_path: Path) -> None:
    (tmp_path / "tr.py").write_text(SCRIPT, encoding="utf-8")
    (tmp_path / "framedown.toml").write_text(
        f'[translate]\nengine = "command"\ncommand = [{json.dumps(sys.executable)}, {json.dumps(str(tmp_path / "tr.py"))}]\n',
        encoding="utf-8",
    )
    video = tmp_path / "video.md"
    video.write_text("---\nlang: es\nlanguages: [en, fr]\n---\n# Hola\n", encoding="utf-8")
    result = runner.invoke(cli.app, ["translate", str(video), "--to", "en,fr", "--json"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert [u["lang"] for u in payload["updated"]] == ["en", "fr"]
    assert all(u["filled"] == 1 for u in payload["updated"])
    assert "aloH" in (tmp_path / "i18n" / "fr.yaml").read_text(encoding="utf-8")


def test_translate_failure_exit_4(tmp_path: Path) -> None:
    (tmp_path / "framedown.toml").write_text(
        f'[translate]\ncommand = [{json.dumps(sys.executable)}, "-c", "import sys; sys.exit(1)"]\n',
        encoding="utf-8",
    )
    video = tmp_path / "video.md"
    video.write_text("---\nlang: es\nlanguages: [en]\n---\n# Hola\n", encoding="utf-8")
    result = runner.invoke(cli.app, ["translate", str(video), "--to", "en"])
    assert result.exit_code == 4
    assert "FD-E402" in result.stderr
