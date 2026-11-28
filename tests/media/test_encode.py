"""T-117 — encoding real files, checked with ffprobe (REQ-ENC-001/002/006)."""

from pathlib import Path

import pytest
from tests.helpers.media import ffprobe, solid_png

from framedown.encode import FrameEncoder
from framedown.spec import RenderError

COLORS = [(200, 30, 30), (30, 200, 30), (30, 30, 200)]


def _encode(path: Path, frames: int = 30, fps: int = 30) -> None:
    with FrameEncoder(path, fps=fps, width=320, height=180, quality="draft") as enc:
        for k in range(frames):
            enc.write(solid_png(320, 180, COLORS[k % 3]))


@pytest.mark.req("REQ-ENC-001")
def test_mp4_h264_yuv420p_exact_duration(tmp_path: Path) -> None:
    out = tmp_path / "o.mp4"
    _encode(out)
    info = ffprobe(out)
    [video] = [s for s in info["streams"] if s["codec_type"] == "video"]
    assert (video["codec_name"], video["pix_fmt"]) == ("h264", "yuv420p")
    assert (video["width"], video["height"]) == (320, 180)
    assert video["r_frame_rate"] == "30/1"
    assert int(video["nb_read_frames"]) == 30
    assert abs(float(info["format"]["duration"]) - 1.0) <= 1 / 30


@pytest.mark.req("REQ-ENC-002")
def test_webm_vp9(tmp_path: Path) -> None:
    out = tmp_path / "o.webm"
    _encode(out, frames=10)
    [video] = ffprobe(out)["streams"]
    assert video["codec_name"] == "vp9"
    assert (video["width"], video["height"]) == (320, 180)


@pytest.mark.req("REQ-ENC-002")
def test_gif(tmp_path: Path) -> None:
    out = tmp_path / "o.gif"
    _encode(out, frames=10)
    [video] = ffprobe(out)["streams"]
    assert video["codec_name"] == "gif"
    assert video["width"] == 320


@pytest.mark.req("REQ-ENC-006")
def test_ffmpeg_failure_reports_stderr_tail(tmp_path: Path) -> None:
    out = tmp_path / "o.mp4"
    with (
        pytest.raises(RenderError) as info,
        FrameEncoder(out, fps=30, width=320, height=180, quality="draft") as enc,
    ):
        enc.write(b"not a png at all" * 100)
    assert info.value.exit_code == 4
    assert "ffmpeg" in str(info.value)
    assert len(str(info.value).splitlines()) <= 21
    assert not out.exists()


def test_abort_removes_partial_output(tmp_path: Path) -> None:
    out = tmp_path / "o.mp4"
    enc = FrameEncoder(out, fps=30, width=320, height=180, quality="draft")
    enc.__enter__()
    enc.write(solid_png(320, 180, COLORS[0]))
    enc.abort()
    assert not out.exists()
