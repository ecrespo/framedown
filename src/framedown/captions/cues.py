"""Caption cues from word timings (REQ-CAP-001) and subtitle files (REQ-CAP-002)."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from framedown.spec.models import CaptionCue, Clip, Diagnostic

MAX_CHARS = 42
MAX_LINES = 2
MAX_SECONDS = 7.0
MAX_CPS = 17.0
SENTENCE_END = (".", "?", "!", "…")
OPENING = "¿¡([{«“‘"  # straight quotes open and close: they join the previous word


@dataclass(frozen=True)
class _Word:
    text: str
    start: float
    end: float


def wrap(words: Sequence[str]) -> list[str]:
    """Greedy wrap into lines of at most 42 characters (over-long words are split)."""
    lines: list[str] = []
    current = ""
    for word in words:
        pieces = [word[i : i + MAX_CHARS] for i in range(0, len(word), MAX_CHARS)] or [word]
        for piece in pieces:
            if current and len(current) + 1 + len(piece) <= MAX_CHARS:
                current = f"{current} {piece}"
            else:
                if current:
                    lines.append(current)
                current = piece
    if current:
        lines.append(current)
    return lines


def _fits(words: Sequence[_Word]) -> bool:
    return len(wrap([w.text for w in words])) <= MAX_LINES and words[-1].end - words[0].start <= MAX_SECONDS


def _cue(words: Sequence[_Word], index: int, lang: str) -> CaptionCue:
    start = round(words[0].start, 3)
    end = round(min(words[-1].end, words[0].start + MAX_SECONDS), 3)
    return CaptionCue(
        index=index, start=start, end=max(end, start + 0.001), lines=wrap([w.text for w in words]), lang=lang
    )


def _words(clip: Clip) -> list[_Word]:
    """The clip's words in absolute time; punctuation-only tokens join their word.

    Some engines time punctuation as separate tokens (``highlighted`` ``,``); closing marks join
    the previous word and opening marks (``¿``, ``(``, ``«`` …) the next one.
    """
    words: list[_Word] = []
    prefix: tuple[str, float] | None = None
    for timing in clip.words:
        text, start, end = timing.word, clip.start + timing.start, clip.start + timing.end
        if not any(ch.isalnum() for ch in text):
            if text and text[-1] in OPENING:
                prefix = (prefix[0] + text if prefix else text, prefix[1] if prefix else start)
                continue
            if words:
                last = words[-1]
                words[-1] = _Word(last.text + text, last.start, max(last.end, end))
                continue
        if prefix:
            text, start, prefix = prefix[0] + text, prefix[1], None
        words.append(_Word(text, start, end))
    if prefix:
        words.append(_Word(prefix[0], prefix[1], prefix[1]))
    return words


def build_cues(clips: Sequence[Clip], *, lang: str) -> list[CaptionCue]:
    """Group each clip's words (shifted to absolute time) into cues; cues never span clips."""
    groups: list[list[_Word]] = []
    for clip in clips:
        current: list[_Word] = []
        for word in _words(clip):
            if current and not _fits([*current, word]):
                groups.append(current)
                current = []
            current.append(word)
            if word.text.endswith(SENTENCE_END):
                groups.append(current)
                current = []
        if current:
            groups.append(current)
    return [_cue(group, i, lang) for i, group in enumerate(groups, start=1)]


def cue_findings(cues: Sequence[CaptionCue]) -> list[Diagnostic]:
    """FD-W302: cues faster than 17 characters per second or taller than 2 lines (REQ-CHK-002)."""
    found: list[Diagnostic] = []
    for cue in cues:
        text = " ".join(cue.lines)
        cps = len(text) / (cue.end - cue.start)
        problems = []
        if cps > MAX_CPS:
            problems.append(f"{cps:.1f} characters/s (max 17)")
        if len(cue.lines) > MAX_LINES:
            problems.append(f"{len(cue.lines)} lines (max 2)")
        if problems:
            found.append(
                Diagnostic(
                    code="FD-W302",
                    severity="warning",
                    message=f"caption {cue.index} ({cue.lang}) at {cue.start:.2f}s: {', '.join(problems)}",
                )
            )
    return found


def _stamp(seconds: float, sep: str) -> str:
    ms = round(seconds * 1000)
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{sep}{ms:03d}"


def _blocks(cues: Sequence[CaptionCue], sep: str) -> list[str]:
    return [
        f"{c.index}\n{_stamp(c.start, sep)} --> {_stamp(c.end, sep)}\n" + "\n".join(c.lines) + "\n"
        for c in cues
    ]


def to_srt(cues: Sequence[CaptionCue]) -> str:
    return "\n".join(_blocks(cues, ","))


def to_vtt(cues: Sequence[CaptionCue]) -> str:
    return "WEBVTT\n\n" + "\n".join(_blocks(cues, "."))


def write_captions(cues: Sequence[CaptionCue], output: Path, *, lang: str) -> list[Path]:
    """Write ``<stem>.<lang>.srt`` and ``.vtt`` next to ``output``."""
    srt = output.with_name(f"{output.stem}.{lang}.srt")
    vtt = output.with_name(f"{output.stem}.{lang}.vtt")
    srt.write_text(to_srt(cues), encoding="utf-8")
    vtt.write_text(to_vtt(cues), encoding="utf-8")
    return [srt, vtt]
