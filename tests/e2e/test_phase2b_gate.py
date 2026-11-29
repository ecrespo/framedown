"""T-254 — Phase 2b gate: the MCP server in Docker (REQ-CTR-003, REQ-CTR-004, REQ-CTR-005)."""

import asyncio
import os
import shutil
import socket
import subprocess
import time
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("fastmcp")

from fastmcp import Client
from fastmcp.client.transports import StdioTransport

from tests.helpers.media import ffprobe

ROOT = Path(__file__).parents[2]
IMAGE = "framedown:local"
pytestmark = [
    pytest.mark.docker,
    pytest.mark.skipif(shutil.which("docker") is None, reason="Docker is not installed"),
]


def _docker(*args: str, env: dict[str, str] | None = None, timeout: float = 900) -> str:
    proc = subprocess.run(
        ["docker", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout,
        env={**os.environ, **(env or {})},
    )
    assert proc.returncode == 0, proc.stderr[-2000:]
    return proc.stdout.strip()


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _health(container: str) -> str:
    return _docker("inspect", "--format", "{{.State.Health.Status}}", container)


def _wait_health(container: str, wanted: str, timeout: float) -> str:
    deadline = time.monotonic() + timeout
    status = _health(container)
    while status != wanted and time.monotonic() < deadline:
        time.sleep(1)
        status = _health(container)
    return status


@pytest.fixture(scope="module")
def ids() -> dict[str, str]:
    return {"FRAMEDOWN_UID": str(os.getuid()), "FRAMEDOWN_GID": str(os.getgid())}


@pytest.fixture(scope="module")
def image(ids: dict[str, str]) -> str:
    _docker("compose", "build", env=ids)
    return IMAGE


@pytest.fixture
def service(image: str, ids: dict[str, str], tmp_path: Path) -> Iterator[dict[str, Any]]:
    work = tmp_path / "work"
    work.mkdir()
    port = _free_port()
    env = {**ids, "FRAMEDOWN_WORKDIR": str(work), "FRAMEDOWN_PORT": str(port)}
    project = f"framedown-gate-{uuid.uuid4().hex[:8]}"
    _docker("compose", "-p", project, "up", "-d", env=env)
    try:
        container = _docker("compose", "-p", project, "ps", "-q", "framedown-mcp", env=env)
        yield {"work": work, "port": port, "container": container}
    finally:
        _docker("compose", "-p", project, "down", "--remove-orphans", env=env)


async def _http_loop(port: int) -> dict[str, Any]:
    async with Client(f"http://127.0.0.1:{port}/mcp") as client:
        await client.call_tool("init", {})
        valid = (await client.call_tool("validate", {"path": "video.md"})).structured_content
        job = (await client.call_tool("render", {"path": "video.md", "quality": "draft"})).structured_content
        deadline = time.monotonic() + 300
        while True:
            status = (await client.call_tool("render_status", {"job_id": job["job_id"]})).structured_content
            if status["status"] in {"done", "failed", "cancelled"} or time.monotonic() > deadline:
                return {"valid": valid, "status": status}
            await asyncio.sleep(0.5)


@pytest.mark.e2e
@pytest.mark.req("REQ-CTR-003", "REQ-CTR-005")
def test_compose_http_render(service: dict[str, Any]) -> None:
    assert _wait_health(service["container"], "healthy", 90) == "healthy"
    out = asyncio.run(_http_loop(service["port"]))
    assert out["valid"]["valid"] is True
    assert out["status"]["status"] == "done", out["status"]
    video = service["work"] / out["status"]["outputs"][0]
    assert video.is_file()
    assert video.stat().st_uid == os.getuid()
    [stream] = ffprobe(video)["streams"]
    assert (stream["width"], stream["height"]) == (960, 540)


@pytest.mark.e2e
@pytest.mark.req("REQ-CTR-004")
def test_stdio_docker_run(image: str, tmp_path: Path) -> None:
    (tmp_path / "video.md").write_text("# Hello from Docker\n", encoding="utf-8")
    transport = StdioTransport(
        command="docker",
        args=["run", "-i", "--rm", "-v", f"{tmp_path}:/work", image, "framedown", "mcp", "--root", "/work"],
    )

    async def go() -> dict[str, Any]:
        async with Client(transport) as client:
            return dict((await client.call_tool("validate", {"path": "video.md"})).structured_content)

    assert asyncio.run(go())["valid"] is True


@pytest.mark.e2e
@pytest.mark.req("REQ-CTR-005")
def test_unhealthy_when_port_closed(image: str) -> None:
    container = _docker(
        "run", "-d", "--rm", "--health-interval", "1s", "--health-retries", "2", "--health-start-period", "0s",
        image, "sleep", "60",
    )  # fmt: skip
    try:
        assert _wait_health(container, "unhealthy", 30) == "unhealthy"
    finally:
        _docker("rm", "-f", container)
