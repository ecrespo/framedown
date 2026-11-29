"""T-121 — Phase 1 gate: render the reference video and check it with ffprobe."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.helpers.media import ffprobe

FIXTURES = Path(__file__).parents[1] / "fixtures"


@pytest.mark.e2e
@pytest.mark.req("REQ-ENC-001", "REQ-RND-001", "REQ-CLI-003")
def test_reference_video_renders(tmp_path: Path) -> None:
    source = tmp_path / "reference_demo.md"
    shutil.copy(FIXTURES / "reference_demo.md", source)
    proc = subprocess.run(
        [sys.executable, "-m", "framedown.cli", "render", str(source), "-o", str(tmp_path / "demo.mp4")],
        capture_output=True,
        text=True,
        check=False,
        timeout=600,
    )
    assert proc.returncode == 0, proc.stderr
    info = ffprobe(tmp_path / "demo.mp4")
    [video] = info["streams"]
    assert (video["codec_name"], video["pix_fmt"]) == ("h264", "yuv420p")
    assert (video["width"], video["height"], video["r_frame_rate"]) == (1920, 1080, "30/1")
    assert int(video["nb_read_frames"]) == 840
    assert abs(float(info["format"]["duration"]) - 28.0) <= 1 / 30
