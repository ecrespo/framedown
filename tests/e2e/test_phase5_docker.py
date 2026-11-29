"""T-505 — the pinned image renders the reference fixture with `docker run` (REQ-PKG-005)."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.helpers.media import ffprobe

ROOT = Path(__file__).parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
pytestmark = [
    pytest.mark.docker,
    pytest.mark.e2e,
    pytest.mark.skipif(shutil.which("docker") is None, reason="Docker is not installed"),
]


def _docker(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", *args], cwd=ROOT, capture_output=True, text=True, check=False, timeout=1800
    )


@pytest.mark.req("REQ-PKG-005")
def test_docker_run_renders_the_reference_fixture(tmp_path: Path) -> None:
    build = _docker(
        "build",
        "-t",
        "framedown:local",
        "--build-arg",
        f"UID={os.getuid()}",
        "--build-arg",
        f"GID={os.getgid()}",
        ".",
    )
    assert build.returncode == 0, build.stderr[-2000:]
    shutil.copy(FIXTURES / "reference_demo.md", tmp_path / "video.md")
    shutil.copytree(FIXTURES / "assets", tmp_path / "assets")
    run = _docker(
        "run", "--rm", "-v", f"{tmp_path}:/work", "framedown:local",
        "framedown", "render", "video.md", "-o", "video.mp4", "--json",
    )  # fmt: skip
    assert run.returncode == 0, run.stderr[-2000:]
    [stream] = ffprobe(tmp_path / "video.mp4")["streams"]
    assert int(stream["nb_read_frames"]) == 840
    assert (stream["width"], stream["height"]) == (1920, 1080)
    assert (tmp_path / "video.mp4").stat().st_uid == os.getuid()
