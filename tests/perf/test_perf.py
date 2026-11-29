"""T-122 — performance checks (REQ-PERF-001, REQ-PERF-002)."""

import os
import shutil
import time
from pathlib import Path

import pytest

import framedown

FIXTURES = Path(__file__).parents[1] / "fixtures"


@pytest.mark.req("REQ-PERF-001")
def test_load_and_plan_under_300ms() -> None:
    framedown.plan(framedown.load(FIXTURES / "reference_demo.md"))  # warm imports and plugin cache
    start = time.perf_counter()
    framedown.plan(framedown.load(FIXTURES / "reference_demo.md"))
    assert time.perf_counter() - start < 0.3


@pytest.mark.slow
@pytest.mark.req("REQ-PERF-002")
def test_reference_render_under_180s(tmp_path: Path) -> None:
    shutil.copy(FIXTURES / "reference_demo.md", tmp_path / "reference_demo.md")
    start = time.perf_counter()
    framedown.render(framedown.load(tmp_path / "reference_demo.md"))
    elapsed = time.perf_counter() - start
    print(f"reference render: {elapsed:.1f}s")
    assert elapsed < 180


@pytest.mark.slow
@pytest.mark.req("REQ-PERF-003")
@pytest.mark.skipif((os.cpu_count() or 1) < 8, reason="needs at least 8 cores")
def test_four_workers_halve_the_wall_time(tmp_path: Path) -> None:
    shutil.copy(FIXTURES / "reference_demo.md", tmp_path / "reference_demo.md")
    shutil.copytree(FIXTURES / "assets", tmp_path / "assets")
    video = framedown.load(tmp_path / "reference_demo.md")
    times = {}
    for workers in (1, 4):
        start = time.perf_counter()
        framedown.render(video, output=tmp_path / f"w{workers}.mp4", quality="draft", workers=workers)
        times[workers] = time.perf_counter() - start
    print(f"1 worker: {times[1]:.1f}s, 4 workers: {times[4]:.1f}s")
    assert times[4] <= 0.5 * times[1]
