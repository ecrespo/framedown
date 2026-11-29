"""Word timings for engines that return none (REQ-CAP-003)."""

import importlib.util
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from framedown.audio.narration import NarrationAudio
from framedown.spec.models import Diagnostic, Video, WordTiming


def proportional_words(text: str, duration: float, offset: float = 0.0) -> list[WordTiming]:
    """Spread the words over ``[offset, offset + duration]`` in proportion to their length."""
    words = text.split()
    total = sum(len(w) for w in words) or 1
    timings: list[WordTiming] = []
    t = offset
    for word in words:
        span = duration * len(word) / total
        timings.append(WordTiming(word=word, start=round(t, 6), end=round(t + span, 6)))
        t += span
    return timings


def whisper_available() -> bool:
    return importlib.util.find_spec("faster_whisper") is not None


def whisper_words(text: str, wav: Path, lang: str) -> list[WordTiming]:  # pragma: no cover - engines
    """Align with faster-whisper: its word times, carried over to the narration's own words."""
    from faster_whisper import WhisperModel  # noqa: PLC0415 - optional extra

    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(wav), language=lang, word_timestamps=True)
    heard = [w for s in segments for w in (s.words or [])]
    words = text.split()
    if len(heard) == len(words):
        return [
            WordTiming(word=w, start=float(h.start), end=float(h.end))
            for w, h in zip(words, heard, strict=True)
        ]
    if not heard:
        return []
    start, end = float(heard[0].start), float(heard[-1].end)
    return proportional_words(text, end - start, offset=start)


def fill_timings(
    video: Video, audio: Mapping[str, NarrationAudio], lang: str
) -> tuple[dict[str, NarrationAudio], list[Diagnostic]]:
    """Give every narration without engine timings word times (whisper, else proportional + W301)."""
    filled: dict[str, NarrationAudio] = {}
    diagnostics: list[Diagnostic] = []
    for scene in video.scenes:
        item = audio.get(scene.id)
        if item is None:
            continue
        if item.exact and item.words:
            filled[scene.id] = item
            continue
        narration = scene.narration.get(lang) or scene.narration[video.lang]
        words = whisper_words(narration.text, item.path, lang) if whisper_available() else []
        if not words:
            words = proportional_words(narration.text, item.duration)
            diagnostics.append(
                Diagnostic(
                    code="FD-W301",
                    severity="warning",
                    message="TTS engine returned no word timings; caption times are estimated "
                    '(install "framedown[captions]" for alignment)',
                    file=video.source_path,
                    line=narration.line,
                    scene=scene.id,
                )
            )
        filled[scene.id] = replace(item, words=words)
    return filled, diagnostics
