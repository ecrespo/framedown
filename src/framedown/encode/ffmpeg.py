"""ffmpeg as a subprocess (ADR-003): discovery, command builders, frame pipe (REQ-ENC-*)."""

import contextlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from types import TracebackType
from typing import IO, Literal, Self

from framedown.spec.errors import DependencyError, FormatError, RenderError
from framedown.spec.models import Diagnostic

Quality = Literal["draft", "final"]
GIF_MAX_FPS = 15
GIF_MAX_WIDTH = 960
MISSING = (
    "ffmpeg not found. Install it with your package manager (apt install ffmpeg, brew install ffmpeg), "
    'or pip install "framedown[ffmpeg]", or point FRAMEDOWN_FFMPEG at the binary.'
)


def find_ffmpeg() -> Path:
    env = os.environ.get("FRAMEDOWN_FFMPEG")
    if env and Path(env).is_file():
        return Path(env)
    found = shutil.which("ffmpeg")
    if found:
        return Path(found)
    try:
        import imageio_ffmpeg  # noqa: PLC0415 - optional extra

        return Path(imageio_ffmpeg.get_ffmpeg_exe())
    except ImportError, RuntimeError:
        raise DependencyError(MISSING) from None


def find_ffprobe() -> Path | None:
    env = os.environ.get("FRAMEDOWN_FFPROBE")
    if env and Path(env).is_file():
        return Path(env)
    found = shutil.which("ffprobe")
    return Path(found) if found else None


def video_output_args(output: Path, *, fps: int, width: int, height: int, quality: Quality) -> list[str]:
    ext = output.suffix.lower()
    draft = quality == "draft"
    if ext in {".mp4", ".mkv", ".mov"}:
        return [
            "-c:v",
            "libx264",
            "-preset",
            "veryfast" if draft else "medium",
            "-crf",
            "28" if draft else "18",
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(fps),
            *(["-movflags", "+faststart"] if ext in {".mp4", ".mov"} else []),
        ]
    if ext == ".webm":
        return [
            "-c:v",
            "libvpx-vp9",
            "-crf",
            "40" if draft else "30",
            "-b:v",
            "0",
            "-row-mt",
            "1",
            "-deadline",
            "realtime" if draft else "good",
            "-cpu-used",
            "8" if draft else "2",
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(fps),
        ]
    if ext == ".gif":
        gif_fps = min(GIF_MAX_FPS, fps)
        gif_width = min(GIF_MAX_WIDTH, width)
        graph = (
            f"[0:v]fps={gif_fps},scale={gif_width}:-2:flags=lanczos,split[a][b];"
            "[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4"
        )
        return ["-filter_complex", graph, "-loop", "0"]
    raise FormatError(
        [
            Diagnostic(
                code="FD-E013",
                severity="error",
                message=f"unsupported output format {ext or output.name!r}; use .mp4, .mkv, .webm or .gif",
            )
        ]
    )


def lossless_args(fps: int) -> list[str]:
    """Intermediate segments for parallel workers: lossless RGB H.264 in Matroska."""
    return ["-c:v", "libx264rgb", "-preset", "ultrafast", "-qp", "0", "-r", str(fps)]


def run_ffmpeg(args: list[str]) -> None:
    """Run ffmpeg to completion; raise RenderError with the stderr tail on failure (REQ-ENC-006)."""
    exe = find_ffmpeg()
    proc = subprocess.run(
        [str(exe), "-hide_banner", "-y", *args], capture_output=True, text=True, check=False
    )
    if proc.returncode != 0:
        raise RenderError(_failure(proc.returncode, proc.stderr))


def _failure(code: int, stderr: str) -> str:
    tail = "\n".join(stderr.strip().splitlines()[-20:])
    return f"ffmpeg exited with status {code}:\n{tail}"


class FrameEncoder:
    """Pipe PNG frames into ffmpeg's stdin and write a video file."""

    def __init__(
        self,
        output: Path,
        *,
        fps: int,
        width: int,
        height: int,
        quality: Quality = "final",
        output_args: list[str] | None = None,
    ) -> None:
        self.output = output
        self.args = [
            "-f",
            "image2pipe",
            "-framerate",
            str(fps),
            "-c:v",
            "png",
            "-i",
            "-",
            *(output_args or video_output_args(output, fps=fps, width=width, height=height, quality=quality)),
            "-an",
            str(output),
        ]
        self._proc: subprocess.Popen[bytes] | None = None
        self._stderr: IO[bytes] | None = None

    def __enter__(self) -> Self:
        exe = find_ffmpeg()
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self._stderr = tempfile.TemporaryFile()
        self._proc = subprocess.Popen(
            [str(exe), "-hide_banner", "-loglevel", "error", "-y", *self.args],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=self._stderr,
        )
        return self

    def write(self, frame: bytes) -> None:
        if self._proc is None or self._proc.stdin is None:
            raise RenderError("encoder is not running")
        try:
            self._proc.stdin.write(frame)
        except BrokenPipeError:
            self.close()

    def _stderr_text(self) -> str:
        if self._stderr is None:
            return ""
        self._stderr.seek(0)
        return self._stderr.read().decode("utf-8", "replace")

    def close(self) -> None:
        if self._proc is None:
            return
        proc, self._proc = self._proc, None
        if proc.stdin is not None:
            with contextlib.suppress(BrokenPipeError):
                proc.stdin.close()
        code = proc.wait()
        stderr = self._stderr_text()
        if self._stderr is not None:
            self._stderr.close()
        if code != 0:
            self.output.unlink(missing_ok=True)
            raise RenderError(_failure(code, stderr))

    def abort(self) -> None:
        """Stop ffmpeg and delete the partial output (cancellation, REQ-RND-009)."""
        if self._proc is not None:
            self._proc.kill()
            if self._proc.stdin is not None:
                with contextlib.suppress(BrokenPipeError):
                    self._proc.stdin.close()
            self._proc.wait()
            self._proc = None
        if self._stderr is not None:
            self._stderr.close()
            self._stderr = None
        self.output.unlink(missing_ok=True)

    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None:
        if exc_type is None:
            self.close()
        else:
            self.abort()
