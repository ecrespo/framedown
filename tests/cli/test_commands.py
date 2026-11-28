"""T-119 — CLI commands and exit codes (REQ-CLI-002..006, 008, 013, REQ-PARSE-004)."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from tests.helpers.media import ffprobe
from tests.helpers.png import png_size
from typer.testing import CliRunner

from framedown import cli
from framedown.spec import RenderError
from framedown.spec.schema import video_json_schema

FIXTURES = Path(__file__).parents[1] / "fixtures"
SMALL = "---\nsize: 320x180\nfps: 10\n---\n<!-- duration: 1 -->\n# A\n---\n<!-- duration: 1 -->\n# B\n"
runner = CliRunner()


def _write(tmp_path: Path, text: str = SMALL, name: str = "video.md") -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.req("REQ-CLI-002")
def test_validate_ok_and_errors(tmp_path: Path) -> None:
    assert runner.invoke(cli.app, ["validate", str(FIXTURES / "reference_demo.md")]).exit_code == 0
    bad = _write(tmp_path, "# A\n---\n<!-- transition: spin -->\n# B\n")
    result = runner.invoke(cli.app, ["validate", str(bad)])
    assert result.exit_code == 1
    assert f"{bad}:3: error[FD-E004]:" in result.stderr


@pytest.mark.req("REQ-CLI-002")
def test_validate_json(tmp_path: Path) -> None:
    bad = _write(tmp_path, "<!-- transition: spin -->\n# B\n")
    result = runner.invoke(cli.app, ["validate", str(bad), "--json"])
    assert result.exit_code == 1
    [diag] = json.loads(result.stdout)
    assert (diag["code"], diag["line"], diag["severity"]) == ("FD-E004", 1, "error")


@pytest.mark.req("REQ-CLI-005")
def test_plan_json_and_table() -> None:
    fixture = str(FIXTURES / "reference_demo.md")
    data = json.loads(runner.invoke(cli.app, ["plan", fixture, "--json"]).stdout)
    assert (data["duration"], data["frames"], len(data["scenes"])) == (28.0, 840, 6)
    table = runner.invoke(cli.app, ["plan", fixture])
    assert table.exit_code == 0
    assert "s6" in table.stdout
    assert "28" in table.stdout


@pytest.mark.req("REQ-CLI-003")
def test_render_writes_output(tmp_path: Path) -> None:
    source = _write(tmp_path)
    result = runner.invoke(
        cli.app, ["render", str(source), "-o", str(tmp_path / "out.mp4"), "--quality", "draft"]
    )
    assert result.exit_code == 0, result.stderr
    assert result.stdout.strip() == str(tmp_path / "out.mp4")
    assert int(ffprobe(tmp_path / "out.mp4")["streams"][0]["nb_read_frames"]) == 20


@pytest.mark.req("REQ-CLI-003")
def test_render_overrides_fps_and_size(tmp_path: Path) -> None:
    source = _write(tmp_path)
    result = runner.invoke(cli.app, ["render", str(source), "--fps", "5", "--size", "160x90", "--json"])
    assert result.exit_code == 0, result.stderr
    out = Path(json.loads(result.stdout)["outputs"][0])
    [stream] = ffprobe(out)["streams"]
    assert (stream["width"], stream["height"], stream["r_frame_rate"]) == (160, 90, "5/1")


@pytest.mark.req("REQ-CLI-004")
def test_snapshot_command(tmp_path: Path) -> None:
    source = _write(tmp_path)
    result = runner.invoke(
        cli.app, ["snapshot", str(source), "--at", "0.5,s2.mid", "--out-dir", str(tmp_path / "s")]
    )
    assert result.exit_code == 0, result.stderr
    paths = [Path(p) for p in result.stdout.split()]
    assert [p.name for p in paths] == ["video-0.5.png", "video-1.5.png"]
    assert png_size(paths[0].read_bytes()) == (320, 180)


@pytest.mark.req("REQ-PARSE-004")
def test_schema_command(tmp_path: Path) -> None:
    result = runner.invoke(cli.app, ["schema"])
    assert result.stdout == video_json_schema()
    runner.invoke(cli.app, ["schema", "--out", str(tmp_path / "s.json")])
    assert (tmp_path / "s.json").read_text() == video_json_schema()


@pytest.mark.req("REQ-CLI-006")
def test_install_runs_playwright(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def fake_run(args: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(cli.subprocess, "run", fake_run)
    assert runner.invoke(cli.app, ["install"]).exit_code == 0
    assert calls[0][-4:] == ["install", "chromium", "--only-shell"] or calls[0][-3:] == [
        "chromium",
        "--only-shell",
    ]
    assert "playwright" in calls[0]


@pytest.mark.req("REQ-CLI-006")
def test_doctor_reports_each_check(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "doctor_checks", lambda: {"chromium": True, "ffmpeg": True, "fonts": True})
    ok = runner.invoke(cli.app, ["doctor"])
    assert ok.exit_code == 0
    assert ok.stdout.split("\n")[:3] == ["chromium: ok", "ffmpeg: ok", "fonts: ok"]
    monkeypatch.setattr(cli, "doctor_checks", lambda: {"chromium": False, "ffmpeg": True, "fonts": True})
    bad = runner.invoke(cli.app, ["doctor", "--json"])
    assert bad.exit_code == 3
    assert json.loads(bad.stdout) == {"chromium": "missing", "ffmpeg": "ok", "fonts": "ok"}


@pytest.mark.req("REQ-CLI-006")
def test_doctor_real_environment() -> None:
    assert cli.doctor_checks() == {"chromium": True, "ffmpeg": True, "fonts": True}


@pytest.mark.req("REQ-CLI-008")
def test_exit_code_security(tmp_path: Path) -> None:
    project = tmp_path / "p"
    project.mkdir()
    shutil.copy(FIXTURES / "assets" / "red.png", tmp_path / "red.png")
    source = _write(project, "---\nsize: 320x180\n---\n![](../red.png)\n")
    result = runner.invoke(cli.app, ["render", str(source)])
    assert result.exit_code == 5
    assert "FD-E500" in result.stderr


@pytest.mark.req("REQ-CLI-008")
def test_exit_code_missing_ffmpeg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRAMEDOWN_FFMPEG", str(tmp_path / "nope"))
    monkeypatch.setattr("framedown.encode.ffmpeg.shutil.which", lambda _: None)
    monkeypatch.setitem(__import__("sys").modules, "imageio_ffmpeg", None)
    result = runner.invoke(cli.app, ["render", str(_write(tmp_path))])
    assert result.exit_code == 3
    assert "ffmpeg not found" in result.stderr


@pytest.mark.req("REQ-CLI-008")
def test_missing_browser_exit_3(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FRAMEDOWN_CHROMIUM", str(tmp_path / "no-chromium"))
    result = runner.invoke(cli.app, ["render", str(_write(tmp_path))])
    assert result.exit_code == 3
    assert "framedown install" in result.stderr


@pytest.mark.req("REQ-CLI-008")
def test_exit_code_render_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_: object, **__: object) -> None:
        raise RenderError("ffmpeg exited with status 1:\nbad things")

    monkeypatch.setattr(cli.api, "render", boom)
    result = runner.invoke(cli.app, ["render", str(_write(tmp_path))])
    assert result.exit_code == 4
    assert "bad things" in result.stderr


@pytest.mark.req("REQ-CLI-008")
def test_exit_code_usage_and_interrupt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert runner.invoke(cli.app, ["render"]).exit_code == 2
    assert runner.invoke(cli.app, ["validate", str(tmp_path / "missing.md")]).exit_code == 2

    def interrupt(*_: object, **__: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(cli.api, "render", interrupt)
    assert runner.invoke(cli.app, ["render", str(_write(tmp_path))]).exit_code == 130


@pytest.mark.req("REQ-CLI-013")
def test_rich_only_on_tty_without_no_color() -> None:
    class Stream:
        def __init__(self, tty: bool) -> None:
            self.tty = tty

        def isatty(self) -> bool:
            return self.tty

    assert cli.use_rich(Stream(True), {}) is True
    assert cli.use_rich(Stream(False), {}) is False
    assert cli.use_rich(Stream(True), {"NO_COLOR": "1"}) is False


@pytest.mark.req("REQ-CLI-013")
def test_plain_output_when_not_a_tty(tmp_path: Path) -> None:
    bad = _write(tmp_path, "<!-- transition: spin -->\n# B\n")
    result = runner.invoke(cli.app, ["validate", str(bad)])
    assert "\x1b[" not in result.stderr
    assert result.stderr.startswith(f"{bad}:1: error[FD-E004]")
