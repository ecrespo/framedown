"""Real Kokoro synthesis (needs the package installed and the model download)."""

import pytest

pytest.importorskip("kokoro")

from framedown_kokoro import KokoroEngine


@pytest.mark.engines
def test_english_has_word_timings() -> None:
    speech = KokoroEngine().synthesize("Hello from framedown.", voice=None, lang="en")
    assert speech.duration > 0.5
    assert speech.words
