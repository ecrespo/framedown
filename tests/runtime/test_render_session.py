"""T-115 — browser session, network guard and frame capture (REQ-RND-001/002/003/007)."""

import logging
import threading
from pathlib import Path

import pytest

from framedown.render import BrowserSession, ProgressEvent, capture_frames, in_thread
from framedown.spec import DependencyError, RenderCancelled
from tests.helpers.browser import compile_text
from tests.helpers.png import png_size

DOC = "---\nsize: 320x180\nfps: 10\n---\n<!-- duration: 1 -->\n# A\n---\n<!-- duration: 1 -->\n# B\n"


def _build(tmp_path: Path, doc: str = DOC) -> Path:
    path = tmp_path / "index.html"
    path.write_text(compile_text(doc), encoding="utf-8")
    return path


def _capture(path: Path, frames: range, **kwargs: object) -> list[bytes]:
    out: list[bytes] = []

    def work() -> None:
        with BrowserSession(320, 180) as session:
            page = session.open(path)
            capture_frames(page, frames, fps=10, write=out.append, **kwargs)  # type: ignore[arg-type]

    in_thread(work)
    return out


@pytest.mark.req("REQ-RND-001", "REQ-RND-003")
def test_captures_exact_frame_count_at_video_size(tmp_path: Path) -> None:
    frames = _capture(_build(tmp_path), range(20))
    assert len(frames) == 20
    assert {png_size(f) for f in frames} == {(320, 180)}
    assert frames[0] != frames[15]


@pytest.mark.req("REQ-RND-001")
def test_frame_range_shard(tmp_path: Path) -> None:
    path = _build(tmp_path)
    assert _capture(path, range(12, 15)) == _capture(path, range(20))[12:15]


@pytest.mark.req("REQ-RND-002")
def test_external_requests_are_blocked_and_logged(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    doc = DOC + '\n<img src="https://example.invalid/tracker.png">\n'
    path = _build(tmp_path, doc)
    blocked: list[str] = []

    def work() -> None:
        with BrowserSession(320, 180) as session:
            session.open(path)
            blocked.extend(session.blocked)

    with caplog.at_level(logging.WARNING, logger="framedown.render"):
        in_thread(work)
    assert blocked == ["https://example.invalid/tracker.png"]
    assert "https://example.invalid/tracker.png" in caplog.text


@pytest.mark.req("REQ-RND-002", "REQ-SEC-001")
def test_local_files_other_than_the_page_are_blocked(tmp_path: Path) -> None:
    secret = tmp_path.parent / f"{tmp_path.name}-secret.html"
    secret.write_text("<h1>secret</h1>", encoding="utf-8")
    doc = DOC + f'\n<iframe src="{secret.as_uri()}"></iframe>\n<img src="{secret.as_uri()}">\n'
    path = _build(tmp_path, doc)
    blocked: list[str] = []

    def work() -> None:
        with BrowserSession(320, 180) as session:
            session.open(path)
            blocked.extend(session.blocked)

    in_thread(work)
    assert secret.as_uri() in blocked
    assert path.resolve().as_uri() not in blocked


@pytest.mark.req("REQ-RND-007")
def test_progress_events_every_five_percent(tmp_path: Path) -> None:
    events: list[ProgressEvent] = []
    _capture(_build(tmp_path), range(20), progress=events.append)
    frames = [e.frame for e in events]
    assert frames[-1] == 20
    assert all(e.frames == 20 and e.stage == "capture" for e in events)
    assert all(b - a <= 1 for a, b in zip([0, *frames], frames, strict=False))


def test_cancel_stops_capture(tmp_path: Path) -> None:
    cancel = threading.Event()
    cancel.set()
    with pytest.raises(RenderCancelled):
        _capture(_build(tmp_path), range(20), cancel=cancel)


def test_missing_browser_raises_dependency_error(tmp_path: Path) -> None:
    def work() -> None:
        with BrowserSession(320, 180, executable_path=tmp_path / "no-chromium"):
            pass

    with pytest.raises(DependencyError, match="framedown install"):
        in_thread(work)
