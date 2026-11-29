"""T-610 — Phase 6 gate: every content feature renders (PRD G6; plan §4)."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import framedown
from framedown.importers.marp import marp_to_framedown
from tests.helpers.media import ffprobe

ROOT = Path(__file__).parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
pytestmark = [pytest.mark.e2e, pytest.mark.slow]


def _ffmpeg(*args: str) -> None:
    subprocess.run([FFMPEG, "-v", "error", "-y", *args], check=True)


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("g6")
    (root / "assets").mkdir()
    _ffmpeg(
        "-f", "lavfi", "-i", "testsrc2=size=640x360", "-frames:v", "1", str(root / "assets" / "pattern.png")
    )
    _ffmpeg(
        "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=15:duration=3",
        "-f", "lavfi", "-i", "sine=frequency=330:duration=3",
        "-c:a", "aac", "-shortest", "-pix_fmt", "yuv420p", str(root / "assets" / "clip.mp4"),
    )  # fmt: skip
    shutil.copy(FIXTURES / "phase6_demo.md", root / "video.md")
    return root


def test_fixture_is_clean(project: Path) -> None:
    errors = [d for d in framedown.validate(project / "video.md") if d.severity == "error"]
    assert errors == []
    assert [s.layout for s in framedown.plan(framedown.load(project / "video.md")).scenes] == [
        "code", "mermaid", "line", "donut", "quote", "split", "media",
    ]  # fmt: skip


@pytest.mark.req("REQ-FMT-013", "REQ-LAY-002", "REQ-LAY-008", "REQ-FMT-008")
def test_animated_states_change_at_documented_times(project: Path) -> None:
    video = framedown.load(project / "video.md")
    plan = framedown.plan(video)
    code, mermaid, line, _donut, _quote, split, _media = plan.scenes
    code_el = next(e for e in code.elements if e.kind == "code")
    window = (code.visible_end - code_el.end) / 2
    times = {
        "step1": code_el.end + window / 2,
        "step2": code_el.end + 1.5 * window,
        "nodes_early": mermaid.start + 0.3,
        "nodes_done": mermaid.visible_end - 0.1,
        "line_start": line.start + 0.05,
        "line_done": line.start + 0.25 + 1.3,
        "kb_start": split.start + 0.6,
        "kb_end": split.visible_end - 0.1,
    }
    shots = framedown.snapshot(video, list(times.values()), out_dir=project / "shots")
    png = dict(zip(times, (p.read_bytes() for p in shots), strict=True))
    for a, b in (
        ("step1", "step2"),
        ("nodes_early", "nodes_done"),
        ("line_start", "line_done"),
        ("kb_start", "kb_end"),
    ):
        assert png[a] != png[b], (a, b)


@pytest.mark.req("REQ-RND-008", "REQ-FMT-011", "REQ-FMT-014")
def test_full_render(project: Path) -> None:
    video = framedown.load(project / "video.md")
    expected = framedown.plan(video).frames
    out = framedown.render(video, output=project / "out.mp4", quality="final").outputs[0]
    streams = {s["codec_type"]: s for s in ffprobe(out)["streams"]}
    assert int(streams["video"]["nb_read_frames"]) == expected
    assert "audio" in streams  # the clip's sound
    clip = framedown.plan(video).scenes[-1]
    md5 = subprocess.run(
        [FFMPEG, "-v", "error", "-ss", f"{clip.start:.3f}", "-t", "1.5", "-i", str(out), "-f", "framemd5", "-"],
        capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    hashes = [row.rsplit(",", 1)[-1].strip() for row in md5.splitlines() if not row.startswith("#")]
    assert len(set(hashes)) > 5  # the clip moves


@pytest.mark.req("REQ-CLI-011", "REQ-EXP-003", "REQ-EXP-004")
def test_marp_import_render_and_round_trip(project: Path) -> None:
    deck = project / "deck.md"
    deck.write_text(
        (FIXTURES / "marp_deck.md")
        .read_text(encoding="utf-8")
        .replace("assets/red.png", "assets/pattern.png"),
        encoding="utf-8",
    )
    converted = framedown.import_marp(deck, force=True)
    assert [d for d in framedown.validate(converted) if d.severity == "error"] == []
    video = framedown.load(converted)
    result = framedown.render(video, output=project / "deck.mp4", quality="draft", tts="tone")
    # narrated slides are duration: auto (REQ-EXP-005): compare with the render's own timeline
    assert int(ffprobe(result.outputs[0])["streams"][0]["nb_read_frames"]) == result.frames
    exported = framedown.export(video, "marp", output=project / "marp")
    again = framedown.loads(marp_to_framedown(exported.read_text(encoding="utf-8")))
    assert len(again.scenes) == len(video.scenes)
    assert [s.narration.keys() for s in again.scenes] == [s.narration.keys() for s in video.scenes]


@pytest.mark.req("REQ-PERF-004")
def test_traceability_phase_6() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "traceability.py"), "--phase", "6"],
        capture_output=True,
        text=True,
        check=False,
        cwd=ROOT,
    )
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]
    assert re.search(r"OK: \d+ MUST requirements traced", result.stdout)
