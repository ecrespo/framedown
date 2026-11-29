"""Phase 6 security review — ffmpeg inputs are demuxed by extension, local files only (REQ-SEC-001)."""

import shutil
import subprocess
from pathlib import Path

import pytest

from framedown.media.video import extract_frames, has_audio
from framedown.spec import RenderError

FFMPEG = shutil.which("ffmpeg")
pytestmark = pytest.mark.skipif(FFMPEG is None, reason="ffmpeg is required")


@pytest.mark.req("REQ-SEC-001")
def test_playlist_disguised_as_mp4_cannot_read_other_files(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    secret = outside / "secret.ts"
    subprocess.run(
        [
            FFMPEG,
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=64x36:rate=5:duration=1",
            "-f",
            "mpegts",
            str(secret),
        ],
        check=True,
    )
    project = tmp_path / "project"
    project.mkdir()
    fake = project / "clip.mp4"
    fake.write_text(
        f"#EXTM3U\n#EXT-X-TARGETDURATION:1\n#EXTINF:1,\nfile:{secret}\n#EXT-X-ENDLIST\n", encoding="utf-8"
    )
    with pytest.raises(RenderError):
        extract_frames(fake, start=0, duration=1, fps=5, width=64, cache_dir=tmp_path / "cache")
    assert has_audio(fake) is False


def test_real_clips_still_work(tmp_path: Path) -> None:
    for name in ("a.mp4", "b.mov", "c.webm"):
        clip = tmp_path / name
        codec = ["-c:v", "libvpx-vp9"] if name.endswith("webm") else ["-pix_fmt", "yuv420p"]
        subprocess.run(
            [
                FFMPEG,
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=64x36:rate=5:duration=1",
                *codec,
                str(clip),
            ],
            check=True,
        )
        assert (
            len(extract_frames(clip, start=0, duration=1, fps=5, width=64, cache_dir=tmp_path / "cache")) == 5
        )
