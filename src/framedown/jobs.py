"""Background render jobs (data model §2.8): queued → running → done | failed | cancelled."""

import threading
import time
import uuid
from collections.abc import Callable
from typing import Any, Literal

from pydantic import BaseModel

from framedown import api
from framedown.render import ProgressCallback, ProgressEvent
from framedown.spec.errors import FormatError, FramedownError, RenderCancelled
from framedown.spec.models import Diagnostic, Video

Status = Literal["queued", "running", "done", "failed", "cancelled"]
TERMINAL = {"done", "failed", "cancelled"}
_EPOCH = time.monotonic()


class RenderJob(BaseModel):
    id: str
    status: Status = "queued"
    stage: Literal["audio", "compile", "capture", "encode"] | None = None
    frame: int = 0
    frames: int = 0
    progress: float = 0.0
    outputs: list[str] = []
    error: str | None = None
    created_at: float = 0.0
    updated_at: float = 0.0


Runner = Callable[..., api.RenderResult]


class JobManager:
    """Runs each render in its own thread; jobs live for the manager's lifetime."""

    def __init__(self, runner: Runner | None = None) -> None:
        self._runner = runner or api.render
        self._lock = threading.Lock()
        self._jobs: dict[str, RenderJob] = {}
        self._cancel: dict[str, threading.Event] = {}
        self._finished: dict[str, threading.Event] = {}

    def _update(self, job_id: str, **changes: Any) -> RenderJob:
        with self._lock:
            job = self._jobs[job_id]
            if job.status in TERMINAL:
                return job.model_copy()
            job = job.model_copy(update={**changes, "updated_at": time.monotonic() - _EPOCH})
            self._jobs[job_id] = job
            return job.model_copy()

    def submit(
        self, video: Video, *, on_progress: ProgressCallback | None = None, **options: Any
    ) -> RenderJob:
        job_id = uuid.uuid4().hex
        now = time.monotonic() - _EPOCH
        job = RenderJob(id=job_id, created_at=now, updated_at=now)
        cancel, finished = threading.Event(), threading.Event()
        with self._lock:
            self._jobs[job_id] = job
            self._cancel[job_id] = cancel
            self._finished[job_id] = finished

        def progress(event: ProgressEvent) -> None:
            if event.stage in {"audio", "compile", "capture", "encode"}:
                self._update(
                    job_id,
                    stage=event.stage,
                    frame=event.frame,
                    frames=event.frames,
                    progress=round(event.fraction, 4) if event.frames else 0.0,
                )
            if on_progress is not None:
                on_progress(event)

        def work() -> None:
            try:
                if cancel.is_set():
                    raise RenderCancelled("render cancelled")
                self._update(job_id, status="running")
                result = self._runner(video, progress=progress, cancel=cancel, **options)
                self._update(
                    job_id,
                    status="done",
                    progress=1.0,
                    frame=result.frames,
                    frames=result.frames,
                    outputs=[str(p) for p in result.outputs],
                )
            except RenderCancelled:
                self._update(job_id, status="cancelled")
            except FramedownError as exc:
                self._update(job_id, status="failed", error=exc.text)
            except Exception as exc:
                self._update(job_id, status="failed", error=f"FD-E601: {type(exc).__name__}: {exc}")
            finally:
                finished.set()

        threading.Thread(target=work, name=f"framedown-job-{job_id[:8]}", daemon=True).start()
        return self.status(job_id)

    def _get(self, job_id: str) -> RenderJob:
        with self._lock:
            job = self._jobs.get(job_id)
        if job is None:
            raise FormatError(
                [Diagnostic(code="FD-E603", severity="error", message=f"unknown render job {job_id!r}")]
            )
        return job.model_copy()

    def status(self, job_id: str) -> RenderJob:
        return self._get(job_id)

    def cancel(self, job_id: str) -> RenderJob:
        job = self._get(job_id)
        if job.status in TERMINAL:
            return job
        self._cancel[job_id].set()
        if job.status == "queued":
            return self._update(job_id, status="cancelled")
        return self._get(job_id)

    def wait(self, job_id: str, timeout: float | None = None) -> RenderJob:
        self._get(job_id)
        self._finished[job_id].wait(timeout)
        return self._get(job_id)

    def list(self) -> list[RenderJob]:
        with self._lock:
            return [j.model_copy() for j in self._jobs.values()]
