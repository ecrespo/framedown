"""TTS plugin protocol (API §D.4)."""

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from framedown.spec.models import WordTiming

SAMPLE_RATE = 48_000


@dataclass(frozen=True)
class Speech:
    """48 kHz mono PCM16 WAV bytes, duration in seconds, optional word timings (clip-relative)."""

    wav: bytes
    duration: float
    words: list[WordTiming] | None


Voice = dict[str, Any]  # {"id": str, "lang": str, "gender"?: str}


@runtime_checkable
class TTSEngine(Protocol):
    name: str
    version: str
    cloud: bool
    priority: int

    def voices(self, lang: str | None = None) -> list[Voice]: ...

    def synthesize(self, text: str, *, voice: str | None, lang: str) -> Speech: ...
