"""T-605 — embedded video: frames pre-extracted at the video fps, clip audio mixed (REQ-RND-008)."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import framedown
from tests.helpers.media import ffprobe

FFMPEG = shutil.which("ffmpeg")
pytestmark = pytest.mark.skipif(FFMPEG is None, reason="ffmpeg is required")


def _clip(path: Path, *, audio: bool = True) -> Path:
    args = [FFMPEG, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=160x90:rate=10:duration=3"]
    if audio:
        args += ["-f", "lavfi", "-i", "sine=frequency=440:duration=3", "-c:a", "aac", "-shortest"]
    subprocess.run([*args, "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


def _project(tmp_path: Path, attrs: str = "") -> Path:
    _clip(tmp_path / "clip.mp4")
    doc = tmp_path / "video.md"
    doc.write_text(
        f"---\nsize: 160x90\nfps: 10\n---\n<!-- layout: media, duration: 2, enter: none -->\n![demo](clip.mp4){attrs}\n",
        encoding="utf-8",
    )
    return doc


@pytest.mark.req("REQ-RND-008")
def test_frames_follow_the_clip(tmp_path: Path) -> None:
    doc = _project(tmp_path, "{start=0.5}")
    html = framedown.api.preview_page(doc)
    spec = json.loads(
        re.search(r'data-fd-frames="([^"]+)"', html)[1].replace("&#34;", '"').replace("&quot;", '"')
    )  # type: ignore[index]
    assert spec["fps"] == 10
    assert len(spec["srcs"]) == 20
    assert all(s.startswith("data:image/jpeg;base64,") for s in spec["srcs"])
    assert len(set(spec["srcs"])) > 10  # the test pattern moves
    assert list((tmp_path / ".framedown" / "cache" / "video").iterdir())  # cached for the next build


@pytest.mark.req("REQ-RND-008")
def test_render_has_moving_frames_and_clip_audio(tmp_path: Path) -> None:
    doc = _project(tmp_path)
    out = framedown.render(framedown.load(doc), output=tmp_path / "out.mp4").outputs[0]
    streams = {s["codec_type"]: s for s in ffprobe(out)["streams"]}
    assert int(streams["video"]["nb_read_frames"]) == 20
    assert "audio" in streams
    level = subprocess.run(
        [FFMPEG, "-i", str(out), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    assert float(re.search(r"mean_volume: (-?[\d.]+) dB", level)[1]) > -40  # type: ignore[index]
    md5 = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(out), "-f", "framemd5", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    hashes = [line.rsplit(",", 1)[-1].strip() for line in md5.splitlines() if not line.startswith("#")]
    assert len(set(hashes)) > 10


def test_muted_clip_has_no_audio_stream(tmp_path: Path) -> None:
    doc = _project(tmp_path, "{muted}")
    out = framedown.render(framedown.load(doc), output=tmp_path / "m.mp4").outputs[0]
    assert {s["codec_type"] for s in ffprobe(out)["streams"]} == {"video"}
