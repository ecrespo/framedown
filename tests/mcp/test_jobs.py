"""T-209 — MCP render jobs, progress notifications and cancellation (REQ-MCP-002, REQ-MCP-003)."""

import asyncio
import time
from pathlib import Path
from typing import Any

import pytest
from fastmcp import Client

from framedown.mcp import create_server
from tests.helpers.media import ffprobe
from tests.mcp.conftest import run

LONG = "---\nsize: 320x180\nfps: 10\n---\n<!-- duration: 30 -->\n# Long\n"


async def _until(client: Client, job_id: str, states: set[str], timeout: float = 60) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while True:
        status = (await client.call_tool("render_status", {"job_id": job_id})).structured_content
        if status["status"] in states or time.monotonic() > deadline:
            return dict(status)
        await asyncio.sleep(0.05)


@pytest.mark.req("REQ-MCP-002")
def test_render_returns_job_and_reports_progress(project: Path) -> None:
    events: list[tuple[float, float | None, str | None]] = []

    async def on_message(message: Any) -> None:
        # Progress arrives after `render` has returned, so it reaches the session-level handler,
        # not the per-request progress callback.
        note = getattr(message, "root", message)
        if getattr(note, "method", None) == "notifications/progress":
            params = note.params
            events.append((params.progress, params.total, params.message))

    async def go() -> tuple[float, dict[str, Any], dict[str, Any]]:
        async with Client(create_server(project), message_handler=on_message) as client:
            t0 = time.perf_counter()
            started = (
                await client.call_tool("render", {"path": "video.md", "quality": "draft"})
            ).structured_content
            elapsed = time.perf_counter() - t0
            final = await _until(client, started["job_id"], {"done", "failed", "cancelled"})
            await asyncio.sleep(0.1)
            return elapsed, started, final

    elapsed, started, final = run(go())
    assert elapsed < 1
    assert started["status"] in {"queued", "running"}
    assert final["status"] == "done", final
    assert final["outputs"] == ["video.mp4"]
    assert final["progress"] == 1.0
    assert ffprobe(project / "video.mp4")["streams"][0]["width"] == 160
    assert any(message == "capture" and total == 20 for _, total, message in events)


@pytest.mark.req("REQ-MCP-003")
def test_cancel_render(project: Path) -> None:
    (project / "long.md").write_text(LONG, encoding="utf-8")

    async def go() -> tuple[dict[str, Any], float, dict[str, Any]]:
        async with Client(create_server(project)) as client:
            job = (await client.call_tool("render", {"path": "long.md"})).structured_content
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                status = (
                    await client.call_tool("render_status", {"job_id": job["job_id"]})
                ).structured_content
                if status["frame"] > 0:
                    break
                await asyncio.sleep(0.05)
            t0 = time.perf_counter()
            cancelled = (
                await client.call_tool("cancel_render", {"job_id": job["job_id"]})
            ).structured_content
            took = time.perf_counter() - t0
            again = (await client.call_tool("cancel_render", {"job_id": job["job_id"]})).structured_content
            return cancelled, took, again

    cancelled, took, again = run(go())
    assert cancelled["status"] == "cancelled"
    assert took < 2
    assert again["status"] == "cancelled"
    assert not (project / "long.mp4").exists()


def test_unknown_job(call: Any) -> None:
    result = call("render_status", {"job_id": "nope"})
    assert result.is_error
    assert result.content[0].text.startswith("FD-E603")
