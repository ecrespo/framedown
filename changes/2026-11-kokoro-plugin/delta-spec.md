# Delta spec — Kokoro plugin

## PRD — MODIFIED
| ID | Priority | Phase | Requirement (EARS) |
| --- | --- | --- | --- |
| REQ-AUD-003 | MUST | 3 | WHEN `tts` is `auto`, THE SYSTEM SHALL use the installed non-`tone` engine with the highest `priority` (the separate package `framedown-kokoro` provides `kokoro`); IF narration is present, `auto` is selected and no such engine is installed, THEN THE SYSTEM SHALL exit with code 3 suggesting `pip install framedown-kokoro` or `--tts tone`. |
| REQ-PKG-002 | MUST | 0 | THE SYSTEM SHALL declare core dependencies markdown-it-py, mdit-py-plugins, pydantic, jinja2, typer, rich, playwright, pyyaml, pygments and the extras `mcp`, `captions`, `ffmpeg`, `preview`, `tui`, `all`. |

## PRD — ADDED
| REQ-AUD-008 | MUST | 3 | THE SYSTEM's repository SHALL contain the `framedown-kokoro` plugin as a separate distribution (own `pyproject.toml`, entry point `framedown.tts`), and `framedown`'s own dependency closure (all extras) SHALL pass the license gate. |

## PRD §5.1 — MODIFIED row
| 3 · Audio | 0.3 | TTS plugin protocol, built-in deterministic `tone` engine, `framedown-kokoro` plugin package, `duration: auto`, music with ducking, captions (SRT/VTT, burned), whisper alignment (optional) |

## API §D.4 — MODIFIED
`TTSEngine` gains `priority: int` (default 0) used by `auto`.

## Technical design ADR-004 — MODIFIED
**Decision:** Kokoro is the recommended engine, distributed as the separate package
`framedown-kokoro`; framedown itself ships only the protocol and `tone`.
**Why:** Kokoro's dependency closure includes espeak-ng (GPL-3.0) and NVIDIA proprietary
wheels; keeping it out of framedown's extras keeps framedown GPL-free (Art. 3).
