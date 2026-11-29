"""T-212 — Phase 2 gate (PRD G2): an MCP client drives the whole loop with zero hand edits."""

import asyncio
import sys
import time
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("fastmcp")

from fastmcp import Client
from fastmcp.client.transports import StdioTransport

from tests.helpers.media import ffprobe


async def _loop(root: Path) -> dict[str, Any]:
    transport = StdioTransport(command=sys.executable, args=["-m", "framedown", "mcp", "--root", str(root)])
    async with Client(transport) as client:
        call = client.call_tool
        files = (await call("init", {})).structured_content["files"]
        valid = (await call("validate", {"path": "video.md"})).structured_content
        plan = (await call("plan", {"path": "video.md"})).structured_content
        check = (await call("check", {"path": "video.md", "strict": True})).structured_content
        aliases = [f"{s['id']}.mid" for s in plan["scenes"]] + [f"{s['id']}.in" for s in plan["scenes"][1:]]
        shots = await call("snapshot", {"path": "video.md", "at": aliases})
        job = (await call("render", {"path": "video.md", "quality": "draft"})).structured_content
        deadline = time.monotonic() + 300
        while True:
            status = (await call("render_status", {"job_id": job["job_id"]})).structured_content
            if status["status"] in {"done", "failed", "cancelled"} or time.monotonic() > deadline:
                break
            await asyncio.sleep(0.5)
        return {
            "files": files,
            "valid": valid,
            "plan": plan,
            "check": check,
            "shots": shots,
            "status": status,
        }


@pytest.mark.e2e
def test_agent_loop_over_stdio(tmp_path: Path) -> None:
    out = asyncio.run(_loop(tmp_path))
    assert sorted(out["files"]) == ["framedown.toml", "video.md"]
    assert out["valid"]["valid"] is True
    assert out["check"] == {"ok": True, "findings": []}
    images = out["shots"].structured_content["images"]
    assert len(images) == 2 * len(out["plan"]["scenes"]) - 1
    assert [b.type for b in out["shots"].content].count("image") == len(images)
    status = out["status"]
    assert status["status"] == "done", status
    [video] = ffprobe(tmp_path / status["outputs"][0])["streams"]
    assert (video["width"], video["height"]) == (960, 540)
    assert int(video["nb_read_frames"]) == out["plan"]["frames"]
