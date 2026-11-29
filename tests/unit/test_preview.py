"""T-503 — live preview server (REQ-PRV-001, REQ-CLI-010)."""

import socket
import threading
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

pytest.importorskip("starlette")
pytest.importorskip("uvicorn")

import uvicorn

from framedown.preview.server import create_app

DOC = "---\nsize: 320x180\nfps: 10\n---\n# Hello preview\n"


def _port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture
def server(tmp_path: Path) -> Iterator[tuple[str, Path]]:
    video = tmp_path / "video.md"
    video.write_text(DOC, encoding="utf-8")
    port = _port()
    srv = uvicorn.Server(uvicorn.Config(create_app(video), host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=srv.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not srv.started and time.monotonic() < deadline:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", video
    srv.should_exit = True
    thread.join(5)


@pytest.mark.req("REQ-PRV-001")
def test_serves_the_player(server: tuple[str, Path]) -> None:
    url, _ = server
    html = urllib.request.urlopen(url + "/", timeout=10).read().decode()
    assert "Hello preview" in html
    assert 'id="fd-timeline"' in html
    assert "EventSource" in html


@pytest.mark.req("REQ-PRV-001")
def test_reload_event_within_one_second(server: tuple[str, Path]) -> None:
    url, video = server
    stream = urllib.request.urlopen(url + "/events", timeout=10)
    got: list[float] = []

    def read() -> None:
        for line in stream:
            if line.startswith(b"event: reload"):
                got.append(time.monotonic())
                return

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    time.sleep(0.5)  # let the watcher start
    saved = time.monotonic()
    video.write_text(DOC.replace("Hello", "Changed"), encoding="utf-8")
    reader.join(3)
    assert got, "no reload event"
    assert got[0] - saved < 1.0
    assert "Changed preview" in urllib.request.urlopen(url + "/", timeout=10).read().decode()


def test_errors_are_shown_escaped(server: tuple[str, Path]) -> None:
    url, video = server
    video.write_text("<!-- transition: <script>x</script> -->\n# A\n", encoding="utf-8")
    html = urllib.request.urlopen(url + "/", timeout=10).read().decode()
    assert "FD-E004" in html or "FD-E0" in html
    assert "<script>x</script>" not in html


def test_unknown_routes_are_404(server: tuple[str, Path]) -> None:
    url, _ = server
    with pytest.raises(urllib.error.HTTPError) as info:
        urllib.request.urlopen(url + "/video.md", timeout=10)
    assert info.value.code == 404


@pytest.mark.req("REQ-CLI-010")
def test_cli_has_preview() -> None:
    from typer.testing import CliRunner

    from framedown import cli
    from tests.helpers.cli_docs import plain

    result = CliRunner().invoke(cli.app, ["preview", "--help"])
    assert result.exit_code == 0
    assert "--port" in plain(result.stdout)


@pytest.mark.req("REQ-PRV-001", "REQ-SEC-001")
def test_foreign_host_header_is_rejected(server: tuple[str, Path]) -> None:
    """DNS rebinding: a page on evil.example resolving to 127.0.0.1 must not read the preview."""
    url, _ = server
    request = urllib.request.Request(url + "/", headers={"Host": "evil.example:8765"})
    with pytest.raises(urllib.error.HTTPError) as info:
        urllib.request.urlopen(request, timeout=10)
    assert info.value.code == 400
