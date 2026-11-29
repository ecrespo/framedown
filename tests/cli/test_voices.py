"""T-309 — `voices preview` and `render --tts/--allow-cloud` (REQ-AUD-007, REQ-AUD-003, REQ-SEC-003)."""

import json
import wave
from pathlib import Path

import pytest
from typer.testing import CliRunner

from framedown import cli
from tests.helpers.cli_docs import plain

runner = CliRunner()
NARRATED = "---\nsize: 320x180\nfps: 10\n---\n<!-- duration: auto -->\n# A\n\n> [!SAY] Hello there.\n"


@pytest.mark.req("REQ-AUD-007")
def test_voices_preview_writes_a_wav(tmp_path: Path) -> None:
    out = tmp_path / "hi.wav"
    result = runner.invoke(
        cli.app, ["voices", "preview", "--text", "Hello world", "--tts", "tone", "-o", str(out), "--json"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["path"] == str(out)
    with wave.open(str(out)) as wav:
        assert payload["duration"] == pytest.approx(wav.getnframes() / wav.getframerate())


@pytest.mark.req("REQ-AUD-003")
def test_preview_without_engine_exits_3(tmp_path: Path) -> None:
    result = runner.invoke(cli.app, ["voices", "preview", "--text", "Hi", "-o", str(tmp_path / "x.wav")])
    assert result.exit_code == 3
    assert "framedown-kokoro" in result.stderr


@pytest.mark.req("REQ-AUD-003")
def test_render_narration_without_engine_exits_3(tmp_path: Path) -> None:
    video = tmp_path / "video.md"
    video.write_text(NARRATED, encoding="utf-8")
    result = runner.invoke(cli.app, ["render", str(video), "-o", str(tmp_path / "o.mp4")])
    assert result.exit_code == 3
    assert "--tts tone" in result.stderr
    assert not (tmp_path / "o.mp4").exists()


def test_render_accepts_tts_and_allow_cloud_options() -> None:
    result = runner.invoke(cli.app, ["render", "--help"])
    assert "--tts" in plain(result.stdout)
    assert "--allow-cloud" in plain(result.stdout)
