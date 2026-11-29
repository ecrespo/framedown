"""T-211 — `framedown mcp` over stdio and streamable HTTP (REQ-MCP-006)."""

import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from fastmcp import Client
from fastmcp.client.transports import StdioTransport

from tests.mcp.conftest import run


async def _exercise(client: Client) -> tuple[int, dict[str, Any]]:
    async with client:
        tools = await client.list_tools()
        result = await client.call_tool("validate", {"path": "video.md"})
        return len(tools), dict(result.structured_content or {})


@pytest.mark.req("REQ-MCP-006")
def test_stdio(project: Path) -> None:
    transport = StdioTransport(
        command=sys.executable, args=["-m", "framedown", "mcp", "--root", str(project)]
    )
    count, result = run(_exercise(Client(transport)))
    assert count == 15
    assert result["valid"] is True


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.mark.req("REQ-MCP-006")
def test_streamable_http(project: Path) -> None:
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "framedown", "mcp", "--http", "--port", str(port), "--root", str(project)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            with socket.socket() as s:
                if s.connect_ex(("127.0.0.1", port)) == 0:
                    break
            time.sleep(0.1)
        count, result = run(_exercise(Client(f"http://127.0.0.1:{port}/mcp")))
    finally:
        proc.terminate()
        proc.wait(10)
    assert count == 15
    assert result["scenes"] == 2


def test_missing_extra_is_dependency_error(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    from framedown import cli

    monkeypatch.setitem(sys.modules, "framedown.mcp", None)
    result = CliRunner().invoke(cli.app, ["mcp"])
    assert result.exit_code == 3
    assert "framedown[mcp]" in result.stderr
