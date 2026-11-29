"""T-306 — narration/music mix and mux (REQ-AUD-004, REQ-AUD-005, REQ-ENC-004)."""

import math
import wave
from array import array
from pathlib import Path

import numpy as np
import pytest

from framedown.audio.mix import mix_audio, mux_audio
from framedown.encode import FrameEncoder
from framedown.spec.models import Clip, Music
from tests.helpers.media import ffprobe, solid_png

SR = 48_000


def _sine(path: Path, seconds: float, freq: float, amp: float = 0.5) -> Path:
    n = round(seconds * SR)
    samples = array("h", (round(amp * 32767 * math.sin(2 * math.pi * freq * i / SR)) for i in range(n)))
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SR)
        out.writeframes(samples.tobytes())
    return path


def _read(path: Path) -> np.ndarray:
    with wave.open(str(path)) as wav:
        assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (SR, 1, 2)
        return np.frombuffer(wav.readframes(wav.getnframes()), dtype=np.int16).astype(np.float64) / 32767


def _band_db(x: np.ndarray, start: float, end: float, freq: float) -> float:
    seg = x[round(start * SR) : round(end * SR)]
    spectrum = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
    bins = np.fft.rfftfreq(len(seg), 1 / SR)
    band = spectrum[(bins > freq - 20) & (bins < freq + 20)]
    return float(20 * np.log10(band.max() + 1e-12))


def _clip(path: Path, start: float, seconds: float) -> Clip:
    return Clip(kind="narration", src=str(path), start=start, duration=seconds)


@pytest.mark.req("REQ-AUD-004")
def test_narration_placed_to_the_sample(tmp_path: Path) -> None:
    a = _sine(tmp_path / "a.wav", 0.5, 300)
    b = _sine(tmp_path / "b.wav", 0.5, 300)
    out = mix_audio([_clip(a, 0.3, 0.5), _clip(b, 2.3, 0.5)], duration=4.0, output=tmp_path / "mix.wav")
    x = _read(out)
    assert len(x) == 4 * SR
    loud = np.flatnonzero(np.abs(x) > 1e-3)
    assert abs(loud[0] - round(0.3 * SR)) <= 1
    second = loud[loud > SR * 1.5][0]
    assert abs(second - round(2.3 * SR)) <= 1


@pytest.mark.req("REQ-AUD-005")
def test_music_loop_volume_fade_and_ducking(tmp_path: Path) -> None:
    music = _sine(tmp_path / "m.wav", 1.0, 1000, amp=0.8)
    voice = _sine(tmp_path / "v.wav", 2.0, 300, amp=0.5)
    out = mix_audio(
        [_clip(voice, 3.0, 2.0)],
        music=Music(src="m.wav"),
        music_path=music,
        duration=8.0,
        output=tmp_path / "mix.wav",
    )
    x = _read(out)
    assert len(x) == 8 * SR
    rms_free = float(np.sqrt(np.mean(x[round(1.0 * SR) : round(2.0 * SR)] ** 2)))
    assert rms_free == pytest.approx(0.8 / math.sqrt(2) * 0.25, rel=0.05)  # looped, volume 0.25
    assert _band_db(x, 5.6, 6.6, 1000) == pytest.approx(_band_db(x, 1.0, 2.0, 1000), abs=1.0)  # still looping
    tail = float(np.sqrt(np.mean(x[-round(0.05 * SR) :] ** 2)))
    assert tail < rms_free * 0.1  # faded out over the last second
    ducked = _band_db(x, 3.5, 4.5, 1000)
    assert _band_db(x, 1.0, 2.0, 1000) - ducked >= 6.0


@pytest.mark.req("REQ-AUD-005")
def test_music_only_and_silence(tmp_path: Path) -> None:
    music = _sine(tmp_path / "m.wav", 3.0, 1000)
    x = _read(
        mix_audio(
            [],
            music=Music(src="m.wav", volume=0.5),
            music_path=music,
            duration=2.0,
            output=tmp_path / "o.wav",
        )
    )
    assert len(x) == 2 * SR


def _video(path: Path, seconds: float, fps: int = 30) -> Path:
    with FrameEncoder(path, fps=fps, width=320, height=180, quality="draft") as enc:
        for _ in range(round(seconds * fps)):
            enc.write(solid_png(320, 180, (20, 20, 20)))
    return path


@pytest.mark.req("REQ-ENC-004")
@pytest.mark.parametrize(("suffix", "codec"), [(".mp4", "aac"), (".webm", "opus")])
def test_mux_one_audio_stream_matching_duration(tmp_path: Path, suffix: str, codec: str) -> None:
    video = _video(tmp_path / f"v{suffix}", 3.0)
    audio = mix_audio(
        [_clip(_sine(tmp_path / "a.wav", 1.0, 300), 0.3, 1.0)], duration=3.0, output=tmp_path / "a-mix.wav"
    )
    out = mux_audio(video, audio, tmp_path / f"out{suffix}", duration=3.0)
    info = ffprobe(out)
    audio_streams = [s for s in info["streams"] if s["codec_type"] == "audio"]
    [stream] = audio_streams
    assert stream["codec_name"] == codec
    assert int(stream["sample_rate"]) == SR
    [v] = [s for s in info["streams"] if s["codec_type"] == "video"]
    v_dur = int(v["nb_read_frames"]) / 30
    a_dur = float(stream.get("duration") or info["format"]["duration"])
    assert abs(a_dur - v_dur) <= 1 / 30
