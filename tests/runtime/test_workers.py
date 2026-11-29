"""T-502 — parallel workers (REQ-RND-005)."""

import re
import shutil
import subprocess
import threading
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

import framedown
from framedown.render.session import resolve_capture
from framedown.render.workers import shards
from framedown.spec import RenderCancelled
from tests.helpers.media import ffprobe

DOC = (
    "---\nsize: 160x90\nfps: 10\n---\n<!-- duration: 1.5, enter: zoom -->\n# One\n"
    "---\n<!-- duration: 1.5, transition: slide 0.5 -->\n# Two\n- a\n- b\n"
)


@pytest.mark.req("REQ-RND-005")
@given(st.integers(1, 500), st.integers(1, 16))
def test_shards_are_contiguous_and_complete(frames: int, n: int) -> None:
    parts = shards(frames, n)
    assert len(parts) == min(n, frames)
    assert [k for part in parts for k in part] == list(range(frames))
    sizes = [len(p) for p in parts]
    assert max(sizes) - min(sizes) <= 1


def _framemd5(path: Path) -> list[str]:
    exe = shutil.which("ffmpeg")
    assert exe
    out = subprocess.run(
        [exe, "-v", "error", "-i", str(path), "-f", "framemd5", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [line.split(",")[-1].strip() for line in out.splitlines() if not line.startswith("#")]


def _psnr(a: Path, b: Path) -> list[float]:
    """Per-frame PSNR in dB between two videos (inf for identical frames)."""
    exe = shutil.which("ffmpeg")
    assert exe
    out = subprocess.run(
        [exe, "-v", "error", "-i", str(a), "-i", str(b), "-lavfi", "psnr=stats_file=-", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    values = [float(m) for m in re.findall(r"psnr_avg:(\S+)", out)]
    assert len(values) == 30
    return values


@pytest.mark.req("REQ-RND-005")
def test_workers_give_the_same_frames(tmp_path: Path) -> None:
    video = framedown.loads(DOC, base_dir=tmp_path)
    one = framedown.render(video, output=tmp_path / "one.mp4", workers=1).outputs[0]
    three = framedown.render(video, output=tmp_path / "three.mp4", workers=3).outputs[0]
    assert int(ffprobe(three)["streams"][0]["nb_read_frames"]) == 30
    if resolve_capture("auto") == "beginframe":
        # REQ-RND-004: identical frames where capture is deterministic (Linux, BeginFrame)
        assert _framemd5(three) == _framemd5(one)
    else:
        # screenshot capture may antialias differently per browser process: same frames, same order
        assert min(_psnr(three, one)) > 30
    gif = framedown.render(video, output=tmp_path / "w.gif", workers=2).outputs[0]
    assert ffprobe(gif)["streams"][0]["codec_name"] == "gif"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["one.mp4", "three.mp4", "w.gif"]


@pytest.mark.req("REQ-RND-005")
def test_cancel_stops_every_worker(tmp_path: Path) -> None:
    video = framedown.loads(DOC, base_dir=tmp_path)
    cancel = threading.Event()

    def on_progress(event: framedown.api.ProgressEvent) -> None:
        if event.stage == "capture" and event.frame >= 3:
            cancel.set()

    with pytest.raises(RenderCancelled):
        framedown.render(video, output=tmp_path / "c.mp4", workers=3, progress=on_progress, cancel=cancel)
    assert list(tmp_path.iterdir()) == []


def test_concat_paths_are_quoted() -> None:
    from framedown.render.workers import _concat_quote

    assert _concat_quote(Path("/tmp/it's/seg.mkv")) == "'/tmp/it'\\''s/seg.mkv'"
