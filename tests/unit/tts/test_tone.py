"""T-303 — the deterministic `tone` engine (REQ-AUD-002)."""

import io
import wave

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from framedown.tts import select_engine
from framedown.tts.tone import ToneEngine

TEXT = "Reading from memory is forty times faster. Really!"


@pytest.mark.req("REQ-AUD-002")
def test_wav_format_and_timings() -> None:
    speech = ToneEngine().synthesize(TEXT, voice=None, lang="en")
    with wave.open(io.BytesIO(speech.wav)) as wav:
        assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (48000, 1, 2)
        assert wav.getnframes() / 48000 == pytest.approx(speech.duration, abs=1e-6)
    assert speech.words is not None
    assert [w.word for w in speech.words] == TEXT.split()
    starts = [w.start for w in speech.words]
    assert starts == sorted(starts)
    assert all(w.end > w.start for w in speech.words)
    assert speech.words[-1].end <= speech.duration


@pytest.mark.req("REQ-AUD-002")
@settings(max_examples=25, deadline=None)
@given(st.text(alphabet=st.characters(categories=["L", "N", "P", "Zs"]), min_size=1, max_size=80))
def test_identical_input_identical_output(text: str) -> None:
    a = ToneEngine().synthesize(text, voice=None, lang="es")
    b = ToneEngine().synthesize(text, voice=None, lang="es")
    assert a.wav == b.wav
    assert a.words == b.words


@pytest.mark.req("REQ-AUD-002")
def test_tone_is_registered_but_not_auto() -> None:
    engine = select_engine("tone")
    assert (engine.name, engine.cloud) == ("tone", False)
    assert engine.voices()[0]["id"] == "tone"
