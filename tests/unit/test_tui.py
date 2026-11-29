"""T-504 — `framedown tui` (REQ-CLI-012)."""

import asyncio
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("textual")

from textual.widgets import DataTable, ProgressBar

from framedown import api
from framedown.render import in_thread
from framedown.render.progress import ProgressEvent
from framedown.tui.app import FramedownApp

DOC = "---\nsize: 320x180\nfps: 10\n---\n<!-- duration: 2 -->\n# One\n---\n<!-- layout: list, duration: 3 -->\n# Two\n- a\n"


@pytest.fixture
def video(tmp_path: Path) -> Path:
    path = tmp_path / "video.md"
    path.write_text(DOC, encoding="utf-8")
    return path


@pytest.mark.req("REQ-CLI-012")
def test_scenes_validate_snapshot_and_render(video: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: dict[str, Any] = {}

    def fake_snapshot(v: Any, at: list[Any], **kwargs: Any) -> list[Path]:
        calls["snapshot"] = at
        return [video.parent / "shot.png"]

    def fake_render(v: Any, **kwargs: Any) -> api.RenderResult:
        for k in (10, 25, 50):
            kwargs["progress"](ProgressEvent(stage="capture", frame=k, frames=50))
        return api.RenderResult(outputs=[video.parent / "video.mp4"], duration=5.0, frames=50)

    monkeypatch.setattr(api, "snapshot", fake_snapshot)
    monkeypatch.setattr(api, "render", fake_render)

    async def go() -> None:
        app = FramedownApp(video)
        async with app.run_test() as pilot:
            table = app.query_one("#scenes", DataTable)
            assert table.row_count == 2
            assert [str(c) for c in table.get_row_at(1)] == ["s2", "2.00", "3.00", "list"]
            await pilot.press("v")
            await pilot.pause()
            assert "no problems" in app.status_text
            await pilot.press("down", "s")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert calls["snapshot"] == ["s2.mid"]
            assert "shot.png" in app.status_text
            await pilot.press("r")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert app.query_one("#progress", ProgressBar).progress == 50
            assert "video.mp4" in app.status_text

    in_thread(lambda: asyncio.run(go()))  # Playwright's sync fixtures own the main thread's loop


@pytest.mark.req("REQ-CLI-012")
def test_invalid_file_lists_diagnostics(tmp_path: Path) -> None:
    path = tmp_path / "bad.md"
    path.write_text("<!-- transition: spin -->\n# A\n", encoding="utf-8")

    async def go() -> None:
        app = FramedownApp(path)
        async with app.run_test():
            assert "FD-E004" in app.diagnostics_text

    in_thread(lambda: asyncio.run(go()))  # Playwright's sync fixtures own the main thread's loop


def test_cli_tui_help() -> None:
    from typer.testing import CliRunner

    from framedown import cli

    assert CliRunner().invoke(cli.app, ["tui", "--help"]).exit_code == 0
