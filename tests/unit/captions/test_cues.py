"""T-307 — caption cues, SRT/VTT, alignment fallback and FD-W302 (REQ-CAP-001..003, REQ-CHK-002)."""

import itertools
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from framedown.captions import (
    build_cues,
    cue_findings,
    proportional_words,
    to_srt,
    to_vtt,
    write_captions,
)
from framedown.spec.models import CaptionCue, Clip, WordTiming
from framedown.tts.tone import ToneEngine


def _clip(text: str, start: float) -> Clip:
    speech = ToneEngine().synthesize(text, voice=None, lang="en")
    assert speech.words is not None
    return Clip(
        kind="narration", src="x.wav", start=start, duration=speech.duration, lang="en", words=speech.words
    )


TEXT = (
    "Reading from memory is about forty times faster than reading from disk, so every serious "
    "system keeps a cache. The hard part is knowing when to throw things away!"
)


@pytest.mark.req("REQ-CAP-001")
def test_cues_respect_limits_and_word_times() -> None:
    clip = _clip(TEXT, 2.3)
    cues = build_cues([clip], lang="en")
    assert [c.index for c in cues] == list(range(1, len(cues) + 1))
    words = iter(clip.words)
    for cue in cues:
        assert 1 <= len(cue.lines) <= 2
        assert all(len(line) <= 42 for line in cue.lines)
        assert cue.end - cue.start <= 7.0
        cue_words = " ".join(cue.lines).split()
        first = next(words)
        for _ in cue_words[1:]:
            last = next(words)
        last = last if len(cue_words) > 1 else first
        assert abs(cue.start - (clip.start + first.start)) <= 0.1
        assert abs(cue.end - (clip.start + last.end)) <= 0.1
    assert " ".join(" ".join(c.lines) for c in cues) == TEXT
    assert cues[0].lines[-1].endswith((",", "cache.")) or len(cues) > 1


@pytest.mark.req("REQ-CAP-001")
def test_sentence_end_closes_a_cue() -> None:
    cues = build_cues([_clip("Short one. Another short one.", 0.0)], lang="en")
    assert [" ".join(c.lines) for c in cues] == ["Short one.", "Another short one."]


@pytest.mark.req("REQ-CAP-001")
@settings(max_examples=30, deadline=None)
@given(st.lists(st.text(alphabet="abcdefghij.,", min_size=1, max_size=14), min_size=1, max_size=40))
def test_cue_limits_property(words: list[str]) -> None:
    for cue in build_cues([_clip(" ".join(words), 1.0)], lang="en"):
        assert len(cue.lines) <= 2
        assert all(len(line) <= 42 for line in cue.lines)
        assert cue.end - cue.start <= 7.0 + 1e-9
        assert cue.end > cue.start


@pytest.mark.req("REQ-CAP-002")
def test_srt_and_vtt_files(tmp_path: Path) -> None:
    cues = [
        CaptionCue(index=1, start=0.3, end=1.25, lines=["Hello", "world"], lang="en"),
        CaptionCue(index=2, start=61.5, end=3725.004, lines=["Bye"], lang="en"),
    ]
    assert (
        to_srt(cues)
        == "1\n00:00:00,300 --> 00:00:01,250\nHello\nworld\n\n2\n00:01:01,500 --> 01:02:05,004\nBye\n"
    )
    assert to_vtt(cues).startswith("WEBVTT\n\n1\n00:00:00.300 --> 00:00:01.250\nHello\nworld\n")
    paths = write_captions(cues, tmp_path / "video.mp4", lang="es")
    assert [p.name for p in paths] == ["video.es.srt", "video.es.vtt"]
    assert all(p.is_file() for p in paths)


@pytest.mark.req("REQ-CAP-003")
def test_proportional_fallback() -> None:
    words = proportional_words("a bbb cc", 3.0)
    assert [w.word for w in words] == ["a", "bbb", "cc"]
    assert words[0].start == 0.0
    assert words[-1].end == pytest.approx(3.0)
    assert words[1].end - words[1].start == pytest.approx(3 * (words[0].end - words[0].start))
    assert all(a.end <= b.start + 1e-9 for a, b in itertools.pairwise(words))


@pytest.mark.req("REQ-CHK-002")
def test_w302_for_fast_or_tall_cues() -> None:
    fast = CaptionCue(index=1, start=0.0, end=1.0, lines=["this cue is far too fast to read"], lang="en")
    fine = CaptionCue(index=2, start=1.0, end=4.0, lines=["easy to read"], lang="en")
    tall = CaptionCue.model_construct(index=3, start=4.0, end=9.0, lines=["a", "b", "c"], lang="en")
    found = cue_findings([fast, fine, tall])
    assert [(d.code, d.severity) for d in found] == [("FD-W302", "warning"), ("FD-W302", "warning")]
    assert "17" in found[0].message


def test_word_timing_shift_is_absolute() -> None:
    clip = Clip(
        kind="narration",
        src="x",
        start=10.0,
        duration=1.0,
        words=[WordTiming(word="Hi.", start=0.1, end=0.6)],
    )
    [cue] = build_cues([clip], lang="en")
    assert (cue.start, cue.end, cue.lines) == (10.1, 10.6, ["Hi."])


@pytest.mark.req("REQ-CAP-001")
def test_punctuation_tokens_attach_to_their_words() -> None:
    """Engines such as Kokoro time punctuation as separate tokens; captions read as text."""
    tokens = [
        "¿",
        "Listo",
        "?",
        "Code",
        "is",
        "highlighted",
        ",",
        "and",
        "steps",
        "walk",
        ":",
        "first",
        "(",
        "slowly",
        ")",
        ".",
    ]
    words = [WordTiming(word=t, start=i * 0.3, end=i * 0.3 + 0.2) for i, t in enumerate(tokens)]
    clip = Clip(kind="narration", src="x.wav", start=1.0, duration=6.0, lang="en", words=words)
    cues = build_cues([clip], lang="en")
    assert [" ".join(c.lines) for c in cues] == [
        "¿Listo?",
        "Code is highlighted, and steps walk: first (slowly).",
    ]
    assert cues[0].start == 1.0
    assert cues[0].end == pytest.approx(1.0 + 2 * 0.3 + 0.2)
