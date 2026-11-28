"""T-201 — render jobs: state machine, progress and cancellation (REQ-RND-009, REQ-MCP-002/003)."""

import threading
import time
from pathlib import Path
from typing import Any

import pytest

import framedown
from framedown.jobs import JobManager
from framedown.render import ProgressEvent
from framedown.spec import FormatError, RenderCancelled, RenderError

SMALL = "---\nsize: 320x180\nfps: 30\n---\n<!-- duration: 20 -->\n# Long\n"


def _fake(gate: threading.Event | None = None, fail: bool = False):  # type: ignore[no-untyped-def]
    def run(video: Any, *, progress: Any, cancel: threading.Event, **_: Any) -> framedown.RenderResult:
        for k in range(1, 11):
            if cancel.is_set():
                raise RenderCancelled("cancelled")
            if gate is not None:
                gate.wait(5)
            progress(ProgressEvent(stage="capture", frame=k, frames=10))
            time.sleep(0.01)
        if fail:
            raise RenderError("ffmpeg exited with status 1")
        return framedown.RenderResult(outputs=[Path("out.mp4")], duration=1.0, frames=10)

    return run


@pytest.mark.req("REQ-MCP-002")
def test_submit_returns_quickly_and_completes() -> None:
    manager = JobManager(runner=_fake())
    start = time.perf_counter()
    job = manager.submit(framedown.loads("# A\n"))
    assert time.perf_counter() - start < 1
    assert job.status in {"queued", "running"}
    done = manager.wait(job.id, timeout=5)
    assert (done.status, done.progress, done.frame, done.frames) == ("done", 1.0, 10, 10)
    assert done.outputs == ["out.mp4"]
    assert done.stage == "capture"


@pytest.mark.req("REQ-MCP-002")
def test_progress_listener_and_failure() -> None:
    events: list[ProgressEvent] = []
    manager = JobManager(runner=_fake(fail=True))
    job = manager.submit(framedown.loads("# A\n"), on_progress=events.append)
    failed = manager.wait(job.id, timeout=5)
    assert failed.status == "failed"
    assert failed.error is not None
    assert failed.error.startswith("FD-E")
    assert [e.frame for e in events] == list(range(1, 11))


@pytest.mark.req("REQ-MCP-003")
def test_cancel_running_and_terminal_states_frozen() -> None:
    gate = threading.Event()
    manager = JobManager(runner=_fake(gate))
    job = manager.submit(framedown.loads("# A\n"))
    time.sleep(0.05)
    cancelled = manager.cancel(job.id)
    gate.set()
    assert manager.wait(job.id, timeout=2).status == "cancelled"
    assert cancelled.status in {"running", "cancelled"}
    assert manager.cancel(job.id).status == "cancelled"


@pytest.mark.req("REQ-MCP-003")
def test_unknown_job() -> None:
    with pytest.raises(FormatError):
        JobManager(runner=_fake()).status("nope")


@pytest.mark.req("REQ-RND-009")
def test_real_cancel_stops_fast_and_removes_partial(tmp_path: Path) -> None:
    source = tmp_path / "video.md"
    source.write_text(SMALL, encoding="utf-8")
    manager = JobManager()
    started = threading.Event()

    def on_progress(event: ProgressEvent) -> None:
        if event.stage == "capture":
            started.set()

    job = manager.submit(framedown.load(source), quality="draft", on_progress=on_progress)
    assert started.wait(30)
    t0 = time.perf_counter()
    manager.cancel(job.id)
    final = manager.wait(job.id, timeout=5)
    assert final.status == "cancelled"
    assert time.perf_counter() - t0 < 2
    assert not (tmp_path / "video.mp4").exists()
