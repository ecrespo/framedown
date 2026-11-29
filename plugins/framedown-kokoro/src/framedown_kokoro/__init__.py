"""Kokoro TTS engine for framedown (entry point ``framedown.tts: kokoro``)."""

import io
import wave
from collections.abc import Callable
from typing import Any

import numpy as np

from framedown.spec import DependencyError
from framedown.spec.models import WordTiming
from framedown.tts import SAMPLE_RATE, Speech, Voice

KOKORO_RATE = 24_000
# framedown language → (Kokoro lang_code, default voice, voices)
LANGS: dict[str, tuple[str, str, tuple[str, ...]]] = {
    "en": ("a", "af_heart", ("af_heart", "af_bella", "am_michael", "am_fenrir")),
    "en-GB": ("b", "bf_emma", ("bf_emma", "bm_george")),
    "es": ("e", "ef_dora", ("ef_dora", "em_alex")),
    "fr": ("f", "ff_siwis", ("ff_siwis",)),
    "it": ("i", "if_sara", ("if_sara", "im_nicola")),
    "pt": ("p", "pf_dora", ("pf_dora", "pm_alex")),
    "hi": ("h", "hf_alpha", ("hf_alpha", "hm_omega")),
    "ja": ("j", "jf_alpha", ("jf_alpha",)),
    "zh": ("z", "zf_xiaobei", ("zf_xiaobei", "zm_yunjian")),
}


def _default_factory(lang_code: str) -> Any:  # pragma: no cover - needs kokoro
    try:
        from kokoro import KPipeline  # noqa: PLC0415
    except ImportError as exc:
        raise DependencyError("kokoro is not installed; pip install framedown-kokoro") from exc
    return KPipeline(lang_code=lang_code)


def _resample(audio: np.ndarray) -> np.ndarray:
    """24 kHz → 48 kHz by linear interpolation (exactly two output samples per input sample)."""
    n = len(audio)
    if n == 0:
        return audio
    positions = np.arange(2 * n) / 2
    return np.interp(positions, np.arange(n), audio)


def _wav(samples: np.ndarray) -> bytes:
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(SAMPLE_RATE)
        out.writeframes(pcm.tobytes())
    return buffer.getvalue()


class KokoroEngine:
    name = "kokoro"
    version = "0.9"
    cloud = False
    priority = 100

    def __init__(self, pipeline_factory: Callable[[str], Any] = _default_factory) -> None:
        self._factory = pipeline_factory
        self._pipelines: dict[str, Any] = {}

    def voices(self, lang: str | None = None) -> list[Voice]:
        found: list[Voice] = []
        for code, (_, _, names) in LANGS.items():
            if lang and code != lang and code.split("-")[0] != lang:
                continue
            found += [{"id": n, "lang": code, "gender": "female" if n[1] == "f" else "male"} for n in names]
        return found

    def _pipeline(self, lang: str) -> tuple[Any, str]:
        key = lang if lang in LANGS else lang.split("-", maxsplit=1)[0]
        if key not in LANGS:
            raise DependencyError(f"kokoro has no voice for language {lang!r}; available: {', '.join(LANGS)}")
        code, default_voice, _ = LANGS[key]
        if code not in self._pipelines:
            self._pipelines[code] = self._factory(code)
        return self._pipelines[code], default_voice

    def synthesize(self, text: str, *, voice: str | None, lang: str) -> Speech:
        pipeline, default_voice = self._pipeline(lang)
        chunks: list[np.ndarray] = []
        words: list[WordTiming] | None = []
        offset = 0.0
        for result in pipeline(text, voice=voice or default_voice, speed=1.0):
            audio = np.asarray(result.audio, dtype=np.float64).reshape(-1)
            if result.tokens and words is not None:
                for token in result.tokens:
                    if token.start_ts is None or token.end_ts is None or not token.text.strip():
                        continue
                    words.append(
                        WordTiming(word=token.text, start=offset + token.start_ts, end=offset + token.end_ts)
                    )
            else:
                words = None
            chunks.append(audio)
            offset += len(audio) / KOKORO_RATE
        samples = _resample(np.concatenate(chunks) if chunks else np.zeros(0))
        return Speech(wav=_wav(samples), duration=len(samples) / SAMPLE_RATE, words=words or None)
