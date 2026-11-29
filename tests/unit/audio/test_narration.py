"""T-304 — narration storage, synthesis and the speech cache (REQ-FMT-009, REQ-AUD-006)."""

import hashlib
import json
from pathlib import Path

import pytest

import framedown
from framedown.audio.narration import cache_key, synthesize_narration
from framedown.tts import Speech
from framedown.tts.tone import ToneEngine
from tests.helpers.browser import compile_text

DOC = (
    "---\nlang: en\nlanguages: [en, es]\nvoice: v-en\nvoices: {es: v-es}\n---\n"
    "# One\n\n> [!SAY] Hello there.\n\n> [!SAY:es] Hola.\n---\n# Two\n---\n# Three\n\n> [!SAY] Bye now.\n"
)


class Counting(ToneEngine):
    def __init__(self) -> None:
        self.calls: list[tuple[str, str | None, str]] = []

    def synthesize(self, text: str, *, voice: str | None, lang: str) -> Speech:
        self.calls.append((text, voice, lang))
        return super().synthesize(text, voice=voice, lang=lang)


@pytest.mark.req("REQ-FMT-009")
def test_narration_is_stored_and_never_rendered() -> None:
    video = framedown.loads(DOC)
    assert video.scenes[0].narration["en"].text == "Hello there."
    assert video.scenes[0].narration["es"].text == "Hola."
    assert video.scenes[1].narration == {}
    html = compile_text(DOC)
    assert "Hello there." not in html
    assert "Hola." not in html


@pytest.mark.req("REQ-AUD-006")
def test_synthesis_per_scene_and_language(tmp_path: Path) -> None:
    engine = Counting()
    audio = synthesize_narration(framedown.loads(DOC), lang="es", engine=engine, cache_dir=tmp_path)
    assert set(audio) == {"s1", "s3"}
    assert engine.calls == [("Hola.", "v-es", "es"), ("Bye now.", "v-es", "es")]
    clip = audio["s1"]
    assert clip.path.is_file()
    assert clip.path.parent == tmp_path
    assert clip.duration > 0
    assert [w.word for w in clip.words] == ["Hola."]


@pytest.mark.req("REQ-AUD-006")
def test_cache_hits_skip_the_engine(tmp_path: Path) -> None:
    video = framedown.loads(DOC)
    first = Counting()
    synthesize_narration(video, lang="en", engine=first, cache_dir=tmp_path)
    assert len(first.calls) == 2
    second = Counting()
    again = synthesize_narration(video, lang="en", engine=second, cache_dir=tmp_path)
    assert second.calls == []
    assert [w.word for w in again["s3"].words] == ["Bye", "now."]


@pytest.mark.req("REQ-AUD-006")
def test_cache_key_covers_engine_voice_lang_text() -> None:
    engine = ToneEngine()
    key = cache_key(engine, "v", "en", "Hi")
    expected = hashlib.sha256(json.dumps(["tone", "1", "v", "en", "Hi"]).encode()).hexdigest()
    assert key == expected
    assert (
        len(
            {
                key,
                cache_key(engine, "w", "en", "Hi"),
                cache_key(engine, "v", "es", "Hi"),
                cache_key(engine, "v", "en", "Ho"),
            }
        )
        == 4
    )


@pytest.mark.req("REQ-AUD-003")
def test_engine_precedence(tmp_path: Path) -> None:
    from framedown.api import engine_name
    from framedown.config import Config, TTSSettings

    config = Config(tts=TTSSettings(engine="kokoro"))
    front = framedown.loads("---\ntts: tone\n---\n# A\n")
    plain = framedown.loads("# A\n")
    assert engine_name(front, config, "other") == "other"
    assert engine_name(front, config, None) == "tone"
    assert engine_name(plain, config, None) == "kokoro"
    assert engine_name(plain, Config(), None) == "auto"
