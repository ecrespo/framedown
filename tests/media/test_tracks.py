"""T-406 — one file, an audio and a subtitle stream per language (REQ-ENC-005, REQ-I18N-004)."""

import math
import wave
from array import array
from pathlib import Path

import pytest
from tests.helpers.media import ffprobe, solid_png

from framedown.audio.mix import Track, iso639_2, mux_tracks
from framedown.encode import FrameEncoder
from framedown.spec import FormatError

SR = 48_000


def _wav(path: Path, freq: float) -> Path:
    samples = array("h", (round(9000 * math.sin(2 * math.pi * freq * i / SR)) for i in range(SR * 2)))
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SR)
        out.writeframes(samples.tobytes())
    return path


def _video(path: Path) -> Path:
    with FrameEncoder(path, fps=10, width=160, height=90, quality="draft") as enc:
        for _ in range(20):
            enc.write(solid_png(160, 90, (10, 10, 10)))
    return path


def _srt(path: Path, text: str) -> Path:
    path.write_text(f"1\n00:00:00,300 --> 00:00:01,500\n{text}\n", encoding="utf-8")
    return path


def _tracks(tmp_path: Path) -> list[Track]:
    return [
        Track("es", _wav(tmp_path / "es.wav", 300), _srt(tmp_path / "es.srt", "Hola")),
        Track("en", _wav(tmp_path / "en.wav", 400), _srt(tmp_path / "en.srt", "Hello")),
    ]


@pytest.mark.req("REQ-ENC-005")
@pytest.mark.parametrize(("suffix", "subtitle_codec"), [(".mp4", "mov_text"), (".mkv", "subrip")])
def test_streams_per_language(tmp_path: Path, suffix: str, subtitle_codec: str) -> None:
    video = _video(tmp_path / f"v{suffix}")
    out = mux_tracks(video, _tracks(tmp_path), tmp_path / f"out{suffix}", duration=2.0)
    streams = ffprobe(out)["streams"]
    audio = [s for s in streams if s["codec_type"] == "audio"]
    subs = [s for s in streams if s["codec_type"] == "subtitle"]
    assert [s["codec_name"] for s in audio] == ["aac", "aac"]
    assert [s["tags"]["language"] for s in audio] == ["spa", "eng"]
    assert [s["codec_name"] for s in subs] == [subtitle_codec, subtitle_codec]
    assert [s["tags"]["language"] for s in subs] == ["spa", "eng"]
    assert len([s for s in streams if s["codec_type"] == "video"]) == 1


@pytest.mark.req("REQ-I18N-004")
def test_tracks_need_mp4_or_mkv(tmp_path: Path) -> None:
    with pytest.raises(FormatError):
        mux_tracks(tmp_path / "v.webm", _tracks(tmp_path), tmp_path / "out.webm", duration=2.0)


def test_language_without_captions_has_no_subtitle_stream(tmp_path: Path) -> None:
    video = _video(tmp_path / "v.mp4")
    tracks = [
        Track("es", _wav(tmp_path / "es.wav", 300), None),
        Track("en", _wav(tmp_path / "en.wav", 400), _srt(tmp_path / "en.srt", "Hi")),
    ]
    streams = ffprobe(mux_tracks(video, tracks, tmp_path / "o.mp4", duration=2.0))["streams"]
    assert [s["tags"]["language"] for s in streams if s["codec_type"] == "subtitle"] == ["eng"]


def test_iso639_2() -> None:
    assert [iso639_2(x) for x in ("es", "en", "pt-BR", "zh", "xx")] == ["spa", "eng", "por", "zho", "und"]
