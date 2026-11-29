"""T-507 — Phase 5 gate: deterministic capture and exact parallel renders (PRD G5, REQ-RND-004, REQ-RND-005)."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import framedown
from framedown.api import _build, _prepare
from framedown.render import BrowserSession, capture_frames, in_thread

FIXTURES = Path(__file__).parents[1] / "fixtures"
pytestmark = [pytest.mark.e2e, pytest.mark.slow]


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("g5")
    shutil.copy(FIXTURES / "reference_demo.md", root / "video.md")
    shutil.copytree(FIXTURES / "assets", root / "assets")
    return root


def _frame_hashes(html: Path, frames: int, fps: int) -> tuple[list[str], str]:
    out: list[str] = []
    mode: list[str] = []

    def work() -> None:
        with BrowserSession(1920, 1080) as session:
            page = session.open(html)
            mode.append(session.capture)
            capture_frames(
                page,
                range(frames),
                fps=fps,
                write=lambda b: out.append(hashlib.sha256(b).hexdigest()),
                grab=session.grabber(page),
            )

    in_thread(work)
    return out, mode[0]


@pytest.mark.req("REQ-RND-004")
@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="BeginFrame is the Linux path")
def test_reference_frames_identical_across_runs(project: Path) -> None:
    video = framedown.load(project / "video.md")
    config, timeline = _prepare(video, None)
    html = _build(video, timeline, config, project / "build")
    first, mode = _frame_hashes(html, timeline.frames, video.fps)
    second, _ = _frame_hashes(html, timeline.frames, video.fps)
    assert mode == "beginframe"
    assert len(first) == timeline.frames == 840
    assert first == second


def _framemd5(path: Path) -> list[str]:
    exe = shutil.which("ffmpeg")
    assert exe
    out = subprocess.run(
        [exe, "-v", "error", "-i", str(path), "-f", "framemd5", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [line.rsplit(",", 1)[-1].strip() for line in out.splitlines() if not line.startswith("#")]


@pytest.mark.req("REQ-RND-005")
def test_four_workers_match_one(project: Path) -> None:
    video = framedown.load(project / "video.md")
    one = framedown.render(video, output=project / "one.mp4", quality="draft").outputs[0]
    four = framedown.render(video, output=project / "four.mp4", quality="draft", workers=4).outputs[0]
    hashes = _framemd5(four)
    assert len(hashes) == 840
    assert hashes == _framemd5(one)
