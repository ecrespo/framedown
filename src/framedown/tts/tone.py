"""`tone`: an offline, deterministic TTS stand-in (REQ-AUD-002).

Each word becomes a short sine burst; identical input gives identical bytes and timings, which
makes it the engine for tests, CI and timing drafts.
"""

import io
import math
import wave
from array import array

from framedown.spec.models import WordTiming
from framedown.tts.base import SAMPLE_RATE, Speech, Voice

PAUSE = 0.08
SENTENCE_PAUSE = 0.25
LEAD = 0.05
FADE = 0.005
AMPLITUDE = 0.3 * 32767
PITCHES = (196.0, 220.0, 246.9, 261.6, 293.7, 329.6, 349.2, 392.0)


def word_length(word: str) -> float:
    letters = sum(ch.isalnum() for ch in word)
    return round(0.12 + 0.045 * letters, 4)


def _burst(samples: array[int], seconds: float, freq: float) -> None:
    n = round(seconds * SAMPLE_RATE)
    fade = max(1, round(FADE * SAMPLE_RATE))
    step = 2 * math.pi * freq / SAMPLE_RATE
    for i in range(n):
        envelope = min(1.0, i / fade, (n - 1 - i) / fade)
        samples.append(round(AMPLITUDE * envelope * math.sin(step * i)))


def _silence(samples: array[int], seconds: float) -> None:
    samples.extend([0] * round(seconds * SAMPLE_RATE))


class ToneEngine:
    name = "tone"
    version = "1"
    cloud = False
    priority = 0

    def voices(self, lang: str | None = None) -> list[Voice]:
        return [{"id": "tone", "lang": lang or "*", "gender": "none"}]

    def synthesize(self, text: str, *, voice: str | None, lang: str) -> Speech:
        samples: array[int] = array("h")
        words: list[WordTiming] = []
        _silence(samples, LEAD)
        for word in text.split():
            start = len(samples) / SAMPLE_RATE
            freq = PITCHES[sum(map(ord, word)) % len(PITCHES)]
            _burst(samples, word_length(word), freq)
            words.append(
                WordTiming(word=word, start=round(start, 6), end=round(len(samples) / SAMPLE_RATE, 6))
            )
            _silence(samples, SENTENCE_PAUSE if word[-1] in ".?!" else PAUSE)
        if not words:
            _silence(samples, 0.1)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(SAMPLE_RATE)
            out.writeframes(samples.tobytes())
        return Speech(wav=buffer.getvalue(), duration=len(samples) / SAMPLE_RATE, words=words)
