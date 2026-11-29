"""Pre-extract video clip frames with ffmpeg, cached per (file, start, duration, fps, width).

The runtime never plays a ``<video>``: it shows the extracted frame for each time (REQ-RND-008),
so renders stay deterministic.
"""

import hashlib
import math
import subprocess
from pathlib import Path

from framedown.encode.ffmpeg import find_ffmpeg, run_ffmpeg

CACHE_VERSION = "1"
DEMUXERS = {".mp4": "mov", ".m4v": "mov", ".mov": "mov", ".webm": "matroska", ".mkv": "matroska"}


def input_args(path: Path) -> list[str]:
    """``-i`` for a user clip: demuxer chosen by extension (never by content, so a playlist or
    concat script named ``.mp4`` is not followed) and only the ``file`` protocol."""
    demuxer = DEMUXERS.get(path.suffix.lower())
    forced = ["-f", demuxer] if demuxer else []
    return ["-protocol_whitelist", "file", *forced, "-i", str(path.resolve())]


JPEG_QUALITY = "3"


def _digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def frame_count(duration: float, fps: int) -> int:
    return max(1, math.ceil(duration * fps - 1e-9))


def extract_frames(
    path: Path, *, start: float, duration: float, fps: int, width: int, cache_dir: Path
) -> list[Path]:
    """JPEG frames of ``path`` from ``start`` for ``duration`` s at ``fps``, at most ``width`` px wide."""
    count = frame_count(duration, fps)
    key = hashlib.sha256(
        f"{CACHE_VERSION}|{_digest(path)}|{start:.6f}|{count}|{fps}|{width}".encode()
    ).hexdigest()
    folder = cache_dir / key
    done = folder / "done"
    if not done.is_file():
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("f-*.jpg"):
            old.unlink()
        run_ffmpeg(
            [
                "-ss", f"{start:.6f}", *input_args(path),
                "-vf", f"fps={fps},scale='min(iw,{width})':-2",
                "-frames:v", str(count), "-q:v", JPEG_QUALITY, "-an",
                str(folder / "f-%05d.jpg"),
            ]
        )  # fmt: skip
        done.write_text(str(count), encoding="utf-8")
    return sorted(folder.glob("f-*.jpg"))


def has_audio(path: Path) -> bool:
    """True when ffmpeg sees an audio stream in ``path``."""
    probe = subprocess.run(
        [str(find_ffmpeg()), "-hide_banner", *input_args(path)],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    return " Audio:" in probe.stderr
