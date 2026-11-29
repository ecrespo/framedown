"""T-311 — Phase 3 gate: narrated render with music and captions (PRD G3, REQ-CAP-001, REQ-ENC-004)."""

import math
import re
import shutil
import subprocess
import wave
from array import array
from pathlib import Path

import numpy as np
import pytest
from tests.helpers.media import ffprobe

import framedown
from framedown.audio.narration import CACHE_DIR, synthesize_narration
from framedown.tts.tone import ToneEngine

FIXTURE = Path(__file__).parents[1] / "fixtures" / "narrated.md"
SR = 48_000
FPS = 30
pytestmark = [pytest.mark.e2e, pytest.mark.slow]


def _bed(path: Path) -> None:
    samples = array("h", (round(0.8 * 32767 * math.sin(2 * math.pi * 1000 * i / SR)) for i in range(SR * 2)))
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SR)
        out.writeframes(samples.tobytes())


def _decode(path: Path) -> np.ndarray:
    exe = shutil.which("ffmpeg")
    assert exe
    raw = subprocess.run(
        [
            exe,
            "-v",
            "error",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-ac",
            "1",
            "-ar",
            str(SR),
            "-f",
            "s16le",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32767


def _band_db(x: np.ndarray, start: float, end: float, freq: float) -> float:
    seg = x[round(start * SR) : round(end * SR)]
    spectrum = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
    bins = np.fft.rfftfreq(len(seg), 1 / SR)
    return float(20 * np.log10(spectrum[(bins > freq - 20) & (bins < freq + 20)].max() + 1e-12))


def _srt_times(path: Path) -> list[tuple[float, float]]:
    def secs(stamp: str) -> float:
        h, m, rest = stamp.split(":")
        s, ms = rest.split(",")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

    pairs = re.findall(
        r"(\d\d:\d\d:\d\d,\d\d\d) --> (\d\d:\d\d:\d\d,\d\d\d)", path.read_text(encoding="utf-8")
    )
    return [(secs(a), secs(b)) for a, b in pairs]


@pytest.fixture(scope="module")
def rendered(tmp_path_factory: pytest.TempPathFactory) -> dict[str, object]:
    root = tmp_path_factory.mktemp("narrated")
    (root / "assets").mkdir()
    _bed(root / "assets" / "bed.wav")
    shutil.copy(FIXTURE, root / "video.md")
    video = framedown.load(root / "video.md")
    result = framedown.render(video, output=root / "video.mp4", tts="tone")
    audio = synthesize_narration(video, lang="en", engine=ToneEngine(), cache_dir=root / CACHE_DIR)
    timeline = framedown.plan(video, narration=audio)
    return {"root": root, "result": result, "audio": audio, "timeline": timeline}


def test_outputs_and_audio_stream(rendered: dict[str, object]) -> None:
    root: Path = rendered["root"]  # type: ignore[assignment]
    result = rendered["result"]
    assert [p.name for p in result.outputs] == ["video.mp4", "video.en.srt", "video.en.vtt"]  # type: ignore[attr-defined]
    info = ffprobe(root / "video.mp4")
    [v] = [s for s in info["streams"] if s["codec_type"] == "video"]
    [a] = [s for s in info["streams"] if s["codec_type"] == "audio"]
    assert (a["codec_name"], int(a["sample_rate"])) == ("aac", SR)
    assert abs(float(a["duration"]) - int(v["nb_read_frames"]) / FPS) <= 1 / FPS


@pytest.mark.req("REQ-TL-006")
def test_auto_durations_fit_the_narration(rendered: dict[str, object]) -> None:
    timeline = rendered["timeline"]
    audio = rendered["audio"]
    s1, s2, s3 = timeline.scenes  # type: ignore[attr-defined]
    for scene in (s1, s3):
        a = audio[scene.id].duration  # type: ignore[index]
        assert scene.duration == math.ceil((a + 0.8) * FPS - 1e-9) / FPS
    assert s2.duration == 3.0
    assert rendered["result"].duration == timeline.duration  # type: ignore[attr-defined]


@pytest.mark.req("REQ-CAP-001")
def test_cues_track_the_words_in_the_final_audio(rendered: dict[str, object]) -> None:
    root: Path = rendered["root"]  # type: ignore[assignment]
    timeline = rendered["timeline"]
    x = _decode(root / "video.mp4")
    cues = _srt_times(root / "video.en.srt")
    words = [(c.start + w.start, c.start + w.end) for c in timeline.audio for w in c.words]  # type: ignore[attr-defined]
    starts = {round(s, 3) for s, _ in words}
    ends = {round(e, 3) for _, e in words}
    for start, end in cues:
        assert min(abs(start - s) for s in starts) <= 0.1
        assert min(abs(end - e) for e in ends) <= 0.1
        # the narration is audible at the cue start in the muxed AAC (tone pitches < 400 Hz)
        seg = x[round(start * SR) : round((start + 0.08) * SR)]
        spectrum = np.abs(np.fft.rfft(seg))
        bins = np.fft.rfftfreq(len(seg), 1 / SR)
        assert spectrum[(bins > 150) & (bins < 450)].max() > spectrum[(bins > 900) & (bins < 1100)].max()


@pytest.mark.req("REQ-AUD-005")
def test_music_is_ducked_under_narration(rendered: dict[str, object]) -> None:
    root: Path = rendered["root"]  # type: ignore[assignment]
    timeline = rendered["timeline"]
    x = _decode(root / "video.mp4")
    s2 = timeline.scenes[1]  # type: ignore[attr-defined]
    free = _band_db(x, s2.start + 0.8, s2.end - 0.3, 1000)  # no narration in scene 2
    clip = timeline.audio[0]  # type: ignore[attr-defined]
    ducked = _band_db(x, clip.start + 0.5, clip.start + 1.5, 1000)
    assert free - ducked >= 6.0
    tail = x[-round(0.05 * SR) :]
    assert float(np.sqrt(np.mean(tail**2))) < 0.01
