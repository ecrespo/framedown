"""Narration synthesis with a content-addressed cache (REQ-AUD-006)."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from framedown.spec.models import Video, WordTiming
from framedown.tts.base import Speech, TTSEngine

CACHE_DIR = Path(".framedown") / "cache" / "tts"


@dataclass(frozen=True)
class NarrationAudio:
    path: Path
    duration: float
    words: list[WordTiming]
    exact: bool  # the engine returned word timings


def cache_key(engine: TTSEngine, voice: str | None, lang: str, text: str) -> str:
    payload = json.dumps([engine.name, engine.version, voice, lang, text])
    return hashlib.sha256(payload.encode()).hexdigest()


def voice_for(video: Video, lang: str) -> str | None:
    if lang in video.voices:
        return video.voices[lang]
    return video.voice if lang == video.lang else None


def _load(base: Path) -> NarrationAudio | None:
    wav, meta = base.with_suffix(".wav"), base.with_suffix(".json")
    if not (wav.is_file() and meta.is_file()):
        return None
    data = json.loads(meta.read_text(encoding="utf-8"))
    words = [WordTiming.model_validate(w) for w in data["words"]]
    return NarrationAudio(path=wav, duration=float(data["duration"]), words=words, exact=bool(data["exact"]))


def _store(base: Path, speech: Speech) -> NarrationAudio:
    base.parent.mkdir(parents=True, exist_ok=True)
    wav = base.with_suffix(".wav")
    wav.write_bytes(speech.wav)
    words = speech.words or []
    meta = {
        "duration": speech.duration,
        "exact": speech.words is not None,
        "words": [w.model_dump() for w in words],
    }
    base.with_suffix(".json").write_text(json.dumps(meta), encoding="utf-8")
    return NarrationAudio(path=wav, duration=speech.duration, words=words, exact=speech.words is not None)


def synthesize_narration(
    video: Video, *, lang: str, engine: TTSEngine, cache_dir: Path
) -> dict[str, NarrationAudio]:
    """Speech for every scene that has narration in ``lang``, keyed by scene id."""
    voice = voice_for(video, lang)
    audio: dict[str, NarrationAudio] = {}
    for scene in video.scenes:
        narration = scene.narration.get(lang) or scene.narration.get(video.lang)  # source fallback
        if narration is None or not narration.text.strip():
            continue
        base = cache_dir / cache_key(engine, voice, lang, narration.text)
        audio[scene.id] = _load(base) or _store(
            base, engine.synthesize(narration.text, voice=voice, lang=lang)
        )
    return audio


def has_narration(video: Video, lang: str) -> bool:
    return any(lang in scene.narration or video.lang in scene.narration for scene in video.scenes)
