"""T-252/T-253 — Dockerfile and docker-compose for the MCP server (REQ-CTR-001, 002, 004, 005)."""

import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parents[2]


def _dockerfile() -> str:
    return (ROOT / "Dockerfile").read_text(encoding="utf-8")


def _final_stage(text: str) -> str:
    return re.split(r"^FROM ", text, flags=re.M)[-1]


@pytest.mark.req("REQ-CTR-001")
def test_dockerfile_installs_runtime_and_runs_non_root() -> None:
    text = _dockerfile()
    assert re.search(r"^FROM python:3\.14-slim\S* AS builder", text, re.M)
    assert "uv sync --locked --no-dev --extra mcp" in text
    final = _final_stage(text)
    assert "ffmpeg" in final
    assert "playwright install --with-deps chromium --only-shell" in final
    assert "PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright" in final
    users = re.findall(r"^USER (\S+)", final, re.M)
    assert users
    assert users[-1] not in {"root", "0"}
    assert re.search(r"^ARG UID=1000", final, re.M)
    assert re.search(r"^ARG GID=1000", final, re.M)
    assert re.search(r"^WORKDIR /work", final, re.M)
    assert re.search(r"^EXPOSE 8000", final, re.M)


@pytest.mark.req("REQ-CTR-001", "REQ-CTR-004")
def test_dockerfile_default_command_serves_http_and_allows_stdio() -> None:
    final = _final_stage(_dockerfile())
    assert "ENTRYPOINT" not in final  # `docker run IMAGE framedown mcp --root /work` replaces CMD (stdio)
    cmd = json.loads(re.search(r"^CMD (.+)$", final, re.M)[1])  # type: ignore[index]
    in_container = "0.0.0.0"  # noqa: S104 - inside the container; compose publishes on 127.0.0.1 only
    assert cmd == ["framedown", "mcp", "--http", "--host", in_container, "--port", "8000", "--root", "/work"]


@pytest.mark.req("REQ-CTR-001")
def test_dockerignore_keeps_the_context_small() -> None:
    ignored = (ROOT / ".dockerignore").read_text(encoding="utf-8").split()
    for entry in (".git", ".venv", "tests", "**/__pycache__", ".framedown"):
        assert entry in ignored


def _compose() -> dict:  # type: ignore[type-arg]
    return dict(yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8")))


@pytest.mark.req("REQ-CTR-002")
def test_compose_service_binds_localhost_and_mounts_project() -> None:
    service = _compose()["services"]["framedown-mcp"]
    assert service["build"]["context"] == "."
    assert set(service["build"]["args"]) == {"UID", "GID"}
    assert service["ports"] == ["127.0.0.1:${FRAMEDOWN_PORT:-8000}:8000"]
    assert service["volumes"] == ["${FRAMEDOWN_WORKDIR:-./work}:/work"]
    assert service["restart"] == "unless-stopped"
    assert service["image"].startswith("framedown")


@pytest.mark.req("REQ-CTR-005")
def test_compose_healthcheck() -> None:
    check = _compose()["services"]["framedown-mcp"]["healthcheck"]
    command = " ".join(check["test"])
    assert "8000" in command
    assert check["interval"]
    assert check["retries"] >= 3


@pytest.mark.req("REQ-PKG-005")
def test_base_image_is_pinned_by_digest() -> None:
    lines = [line for line in _dockerfile().splitlines() if line.startswith("FROM ")]
    assert len(lines) == 2
    digests = {re.search(r"@sha256:([0-9a-f]{64})", line).group(1) for line in lines}  # type: ignore[union-attr]
    assert len(digests) == 1  # builder and runtime share one pinned base
    assert all("python:3.14-slim-trixie@" in line for line in lines)
