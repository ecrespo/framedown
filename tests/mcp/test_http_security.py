"""MCP over HTTP rejects foreign Host and Origin headers (DNS rebinding / browser CSRF; REQ-MCP-005, REQ-SEC-001)."""

from pathlib import Path

import pytest
from starlette.testclient import TestClient

from framedown.mcp import create_server
from framedown.mcp.security import local_only

INIT = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "t", "version": "1"},
    },
}
HEADERS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}


def _client(project: Path, hosts: list[str] | None = None) -> TestClient:
    app = create_server(project).http_app(middleware=local_only(hosts))
    return TestClient(app, base_url="http://127.0.0.1:8000")


@pytest.mark.req("REQ-MCP-005", "REQ-SEC-001")
@pytest.mark.parametrize(
    ("extra", "code"),
    [
        ({"Host": "evil.example:8000"}, 403),
        ({"Origin": "http://evil.example"}, 403),
        ({"Origin": "http://127.0.0.1:8000"}, 200),
        ({"Host": "localhost:8000"}, 200),
        ({}, 200),
    ],
)
def test_only_loopback_hosts_and_origins(project: Path, extra: dict[str, str], code: int) -> None:
    with _client(project) as client:
        response = client.post("/mcp", json=INIT, headers={**HEADERS, **extra})
    assert response.status_code == code


def test_explicit_host_is_allowed(project: Path) -> None:
    with _client(project, ["mcp.internal"]) as client:
        assert (
            client.post("/mcp", json=INIT, headers={**HEADERS, "Host": "mcp.internal:8000"}).status_code
            == 200
        )


def test_extra_hosts_for_bind_addresses() -> None:
    from framedown.mcp.security import extra_hosts

    assert extra_hosts("127.0.0.1") == []
    assert extra_hosts("0.0.0.0") == []  # noqa: S104 - container bind; clients still use localhost
    assert extra_hosts("mcp.internal") == ["mcp.internal"]
