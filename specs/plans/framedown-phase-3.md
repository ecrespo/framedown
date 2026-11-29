# framedown — Implementation Plan · Phase 3 · Audio (0.3)

| Field | Value |
| --- | --- |
| Status | Approved (owner pre-approval; Kokoro packaging decided 2026-11-28) |
| Deltas | `changes/2026-11-kokoro-plugin` |
| Tasks | `specs/tasks/framedown-phase-3-tasks.md` |
| Analyze | `specs/analyze/2026-11-28-phase-3.md` |

## 1. Summary
Narration, music and captions: the TTS plugin protocol with `auto` selection and the cloud
guard, the deterministic `tone` engine, a content-addressed speech cache, `duration: auto`,
narration placement, an ffmpeg audio mix (music loop/trim, volume, fade, side-chain ducking)
muxed as AAC/Opus, caption cues → SRT/VTT, burned captions, `FD-W302`, `voices preview`, real
`list_voices`/`tts_preview` MCP tools, and the separate `framedown-kokoro` package.

## 2. Deliverables
| # | Deliverable | REQs |
| --- | --- | --- |
| D3.1 | Remove the `voice` extra | PKG-002 (modified), AUD-008 |
| D3.2 | `tts/` protocol, registry, `auto`, cloud guard | AUD-001, AUD-003, SEC-003 |
| D3.3 | `tone` engine | AUD-002 |
| D3.4 | Speech cache + narration synthesis | AUD-006, FMT-009 |
| D3.5 | `duration: auto`, narration at +0.3 s | TL-006, AUD-004 |
| D3.6 | Audio mix + mux | AUD-005, ENC-004 |
| D3.7 | Caption cues, SRT/VTT, alignment fallback, W302 | CAP-001…003, CHK-002 |
| D3.8 | Burned captions | CAP-004 |
| D3.9 | CLI `--tts`, `--allow-cloud`, `voices preview`; MCP `tts_preview`, `list_voices` | AUD-007, CLI |
| D3.10 | `plugins/framedown-kokoro` | AUD-008 |
| D3.11 | Gate (G3) | CAP-001, ENC-004 |

## 3. Design notes
- **`tone` engine.** Each word becomes a sine burst whose length is `0.12 + 0.045 × letters`
  seconds, followed by a 0.08 s pause (0.25 s after `.?!`); pitch from a fixed table indexed
  by the word's letters. Pure Python (`array`, `math`, `wave`): identical bytes for identical
  input; word timings exact by construction.
- **Cache.** `.framedown/cache/tts/<sha256>.wav` + `.json` (words), key over
  `(engine, engine.version, voice, lang, text)`; the cache root is the project root.
- **Pipeline.** `api.render`: synthesize narration (stage `audio`) → durations for `auto` →
  timeline (narration clips at `start + 0.3`) → video capture/encode to a temporary file →
  audio mix to WAV (ffmpeg `adelay` + `amix normalize=0`; music `aloop`/`atrim`, `volume`,
  `afade=out`, `sidechaincompress` keyed by the narration) → mux (`-c:v copy`, AAC 192k 48 kHz
  or Opus for WebM, `-t duration`). GIF output gets no audio.
- **Captions.** Words shifted by the clip start; greedy grouping (≤ 42 chars/line, 2 lines,
  ≤ 7 s, break after punctuation). Engines without timings: faster-whisper alignment if the
  `captions` extra is installed, else proportional to characters + `FD-W301`.
- **Burn.** `captions: burn` adds `<div class="fd-captions" data-fd-captions='[…]'>` styled by
  the theme; the runtime (already in place) shows the cue containing *t*.

## 4. Phase gate (executable)
```
uv run pytest -m e2e tests/e2e/test_phase3_gate.py -q
```
Renders a narrated fixture with `--tts tone` and music: ffprobe shows one AAC 48 kHz stream
whose duration is within one frame of the video; SRT/VTT exist; every cue's start/end is
within 100 ms of its first/last word in the mixed timeline; `duration: auto` scenes match
`a + 0.8` rounded up to a frame; the music level drops ≥ 6 dB under narration.

## 5. Risks
| Risk | Mitigation |
| --- | --- |
| ffmpeg filter differences across versions | Filters used exist since ffmpeg 4.x; media tests check levels with `astats`/`volumedetect` tolerances |
| Kokoro install weight | Separate package, `engines` marker, never in CI's default jobs |
| Caption timing drift from `amix` | Clips placed with `adelay` in samples; cues computed from the same offsets |

## Constitution check
Art. 3: Kokoro outside framedown (delta). Art. 4: `tone` deterministic; audio never touches the
browser. Art. 7: cloud engines need `allow_cloud` (`FD-E502`).
