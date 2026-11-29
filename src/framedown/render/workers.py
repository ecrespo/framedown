"""Parallel capture: contiguous shards in separate browsers (REQ-RND-005)."""

import threading
from collections.abc import Callable
from pathlib import Path

from framedown.encode.ffmpeg import FrameEncoder, Quality, lossless_args, run_ffmpeg, video_output_args
from framedown.render.progress import ProgressCallback, ProgressEvent, progress_step
from framedown.render.session import BrowserSession, capture_frames
from framedown.spec.errors import RenderCancelled


def shards(frames: int, n: int) -> list[range]:
    """Split ``range(frames)`` into ``min(n, frames)`` contiguous, nearly equal ranges."""
    n = max(1, min(n, frames))
    size, extra = divmod(frames, n)
    parts: list[range] = []
    start = 0
    for i in range(n):
        end = start + size + (1 if i < extra else 0)
        parts.append(range(start, end))
        start = end
    return parts


class _Progress:
    def __init__(self, total: int, callback: ProgressCallback | None) -> None:
        self.total = total
        self.callback = callback
        self.done = 0
        self.step = progress_step(total)
        self.lock = threading.Lock()

    def tick(self) -> None:
        if self.callback is None:
            return
        with self.lock:
            self.done += 1
            if self.done % self.step == 0 or self.done == self.total:
                self.callback(ProgressEvent(stage="capture", frame=self.done, frames=self.total))


def capture_parallel(
    html: Path,
    target: Path,
    tmp: Path,
    *,
    width: int,
    height: int,
    fps: int,
    frames: int,
    workers: int,
    quality: Quality,
    progress: ProgressCallback | None = None,
    cancel: threading.Event | None = None,
) -> None:
    """Capture shards concurrently into lossless segments, then encode them once into ``target``."""
    parts = shards(frames, workers)
    segments = [tmp / f"segment-{i:03d}.mkv" for i in range(len(parts))]
    stop = threading.Event()
    errors: list[BaseException] = []
    counter = _Progress(frames, progress)

    def stopped() -> bool:
        return stop.is_set() or (cancel is not None and cancel.is_set())

    def shard(part: range, segment: Path) -> None:
        try:
            with (
                BrowserSession(width, height) as session,
                FrameEncoder(
                    segment, fps=fps, width=width, height=height, output_args=lossless_args(fps)
                ) as enc,
            ):
                page = session.open(html)
                grab = session.grabber(page)

                def write(png: bytes) -> None:
                    enc.write(png)
                    counter.tick()

                capture_frames(page, part, fps=fps, write=write, cancel=_Flag(stopped), grab=grab)
        except BaseException as exc:
            errors.append(exc)
            stop.set()

    threads = [
        threading.Thread(target=shard, args=(p, s), name=f"framedown-worker-{i}", daemon=True)
        for i, (p, s) in enumerate(zip(parts, segments, strict=True))
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if cancel is not None and cancel.is_set():
        raise RenderCancelled("render cancelled")
    if errors:
        real = [e for e in errors if not isinstance(e, RenderCancelled)]
        raise (real or errors)[0]
    listing = tmp / "segments.txt"
    listing.write_text("".join(f"file {_concat_quote(s)}\n" for s in segments), encoding="utf-8")
    args = ["-f", "concat", "-safe", "0", "-i", str(listing)]
    args += video_output_args(target, fps=fps, width=width, height=height, quality=quality)
    try:
        run_ffmpeg([*args, "-an", str(target)])
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    if progress:
        progress(ProgressEvent(stage="encode", frame=frames, frames=frames))


def _concat_quote(path: Path) -> str:
    """Quote a path for ffmpeg's concat demuxer (single quotes; ``'`` becomes ``'\\''``)."""
    return "'" + path.as_posix().replace("'", "'\\''") + "'"


class _Flag(threading.Event):
    """An Event-like view over a predicate (``capture_frames`` only calls ``is_set``)."""

    def __init__(self, predicate: Callable[[], bool]) -> None:
        super().__init__()
        self._predicate = predicate

    def is_set(self) -> bool:
        return self._predicate()
