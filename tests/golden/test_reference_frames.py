"""T-120 — golden frames of the reference fixture (constitution Art. 4, REQ-RT-002).

Regenerate after an intended visual change with ``FRAMEDOWN_UPDATE_GOLDEN=1 uv run pytest tests/golden``
and review the PNGs in ``tests/fixtures/golden`` before committing them.
"""

import os
import shutil
from pathlib import Path

import numpy as np
import pytest

import framedown
from tests.helpers.ssim import decode_gray, ssim, ssim_files

FIXTURES = Path(__file__).parents[1] / "fixtures"
GOLDEN = FIXTURES / "golden"
TIMES = ["s1.mid", "s2.in", "s2.end", "s3.mid", "s4.mid", "s5.in", "s5.end", "s6.end"]
THRESHOLD = 0.98


def test_ssim_helper() -> None:
    rng = np.random.default_rng(7)
    img = rng.integers(0, 255, (60, 80)).astype(np.float64)
    assert ssim(img, img) == pytest.approx(1.0)
    noisy = np.clip(img + rng.normal(0, 40, img.shape), 0, 255)
    assert ssim(img, noisy) < 0.9
    assert ssim(img, img[:50]) == 0.0


@pytest.fixture(scope="module")
def frames(tmp_path_factory: pytest.TempPathFactory) -> list[Path]:
    work = tmp_path_factory.mktemp("golden")
    shutil.copy(FIXTURES / "reference_demo.md", work / "reference_demo.md")
    video = framedown.load(work / "reference_demo.md")
    small = framedown.Video.model_validate({**video.model_dump(), "width": 960, "height": 540})
    return framedown.snapshot(small, list(TIMES), out_dir=work / "shots")


@pytest.mark.req("REQ-RT-002", "REQ-CAP-007")
def test_frames_match_golden(frames: list[Path]) -> None:
    assert len(frames) == len(TIMES)
    if os.environ.get("FRAMEDOWN_UPDATE_GOLDEN"):
        GOLDEN.mkdir(exist_ok=True)
        for alias, path in zip(TIMES, frames, strict=True):
            shutil.copy(path, GOLDEN / f"{alias}.png")
    scores = {
        alias: ssim_files(GOLDEN / f"{alias}.png", path) for alias, path in zip(TIMES, frames, strict=True)
    }
    assert min(scores.values()) >= THRESHOLD, scores


@pytest.mark.req("REQ-RT-002")
def test_second_render_is_identical(frames: list[Path], tmp_path: Path) -> None:
    shutil.copy(FIXTURES / "reference_demo.md", tmp_path / "reference_demo.md")
    video = framedown.load(tmp_path / "reference_demo.md")
    small = framedown.Video.model_validate({**video.model_dump(), "width": 960, "height": 540})
    again = framedown.snapshot(small, list(TIMES), out_dir=tmp_path / "again")
    for first, second in zip(frames, again, strict=True):
        assert ssim(decode_gray(first.read_bytes()), decode_gray(second.read_bytes())) >= 0.999
