# Tasks — framedown Phase 3 (audio)

### T-301 · Drop the `voice` extra
- [x] 2026-11-28 **What:** remove `voice` from extras and `all`; packaging test updated.
- **REQ:** REQ-PKG-002 (modified), REQ-AUD-008 · **Files:** `pyproject.toml`, `tests/unit/test_packaging.py` · **Done:** `uv run pytest tests/unit/test_packaging.py`

### T-302 · TTS protocol, registry, `auto`, cloud guard
- [x] 2026-11-28 **What:** `framedown/tts/base.py` (`Speech`, `Voice`, `TTSEngine`), `select_engine(name, config, allow_cloud)`; `FD-E502`; missing engine → `DependencyError` suggesting `framedown-kokoro`/`--tts tone`.
- **REQ:** REQ-AUD-001, REQ-AUD-003, REQ-SEC-003 · **Files:** `src/framedown/tts/`, `tests/unit/tts/test_registry.py` · **Done:** `uv run pytest tests/unit/tts/test_registry.py`

### T-303 · `tone` engine
- [x] 2026-11-28 **What:** deterministic synthesis, 48 kHz mono PCM16, exact word timings; entry point `tone`.
- **REQ:** REQ-AUD-002 · **Files:** `src/framedown/tts/tone.py`, `tests/unit/tts/test_tone.py` · **Done:** `uv run pytest tests/unit/tts/test_tone.py`

### T-304 · Speech cache and narration synthesis
- [x] 2026-11-28 **What:** `framedown/audio/narration.py`: cache under `.framedown/cache/tts/`, per-scene synthesis for a language.
- **REQ:** REQ-AUD-006, REQ-FMT-009 · **Files:** `src/framedown/audio/`, `tests/unit/audio/test_narration.py` · **Done:** `uv run pytest tests/unit/audio/test_narration.py`

### T-305 · `duration: auto` and narration placement
- [x] 2026-11-28 **What:** timeline durations from narration (`a + 0.8`, ceil to frame), narration clips at `start + 0.3`.
- **REQ:** REQ-TL-006, REQ-AUD-004 · **Files:** `src/framedown/timeline/build.py`, `tests/unit/timeline/test_audio_timing.py` · **Done:** `uv run pytest tests/unit/timeline/test_audio_timing.py`

### T-306 · Audio mix and mux
- [x] 2026-11-28 **What:** `framedown/audio/mix.py` ffmpeg graph (narration, music loop/trim/volume/fade/ducking), mux AAC/Opus into the output; render pipeline wiring.
- **REQ:** REQ-AUD-005, REQ-ENC-004 · **Files:** `src/framedown/audio/mix.py`, `src/framedown/api.py`, `tests/media/test_audio_mix.py` · **Done:** `uv run pytest tests/media/test_audio_mix.py`

### T-307 · Captions
- [x] 2026-11-28 **What:** cue builder, SRT/VTT writers next to outputs, alignment fallback (`FD-W301`), `FD-W302` in `check`.
- **REQ:** REQ-CAP-001, REQ-CAP-002, REQ-CAP-003, REQ-CHK-002 · **Files:** `src/framedown/captions/`, `tests/unit/captions/test_cues.py` · **Done:** `uv run pytest tests/unit/captions`

### T-308 · Burned captions
- [x] 2026-11-28 **What:** compile `[data-fd-captions]` when `captions: burn`; theme styling.
- **REQ:** REQ-CAP-004 · **Files:** `src/framedown/compile/html.py`, `tests/runtime/test_burned_captions.py` · **Done:** `uv run pytest tests/runtime/test_burned_captions.py`

### T-309 · CLI and MCP audio surface
- [x] 2026-11-28 **What:** `render --tts --allow-cloud`, `voices preview`, MCP `tts_preview`/`list_voices` real; skill `voice.md` updated.
- **REQ:** REQ-AUD-007, REQ-SEC-003 · **Files:** `src/framedown/cli.py`, `src/framedown/mcp/server.py`, `tests/cli/test_voices.py`, `tests/mcp/test_audio_tools.py` · **Done:** `uv run pytest tests/cli/test_voices.py tests/mcp/test_audio_tools.py`

### T-310 · `framedown-kokoro` package
- [x] 2026-11-28 **What:** `plugins/framedown-kokoro/` (pyproject, engine adapter resampling 24 → 48 kHz, voices table, NOTICE, README, `engines` tests).
- **REQ:** REQ-AUD-008 · **Files:** `plugins/framedown-kokoro/**`, `tests/unit/test_kokoro_package.py` · **Done:** `uv run pytest tests/unit/test_kokoro_package.py`

### T-311 · Phase 3 gate
- [x] 2026-11-28 **What:** e2e narrated + music render with `tone`; checks in plan §4.
- **REQ:** PRD G3, REQ-CAP-001, REQ-ENC-004 · **Files:** `tests/e2e/test_phase3_gate.py`, `tests/fixtures/narrated.md` · **Done:** `uv run pytest -m e2e tests/e2e/test_phase3_gate.py`

## Traceability matrix
| REQ | Tasks | Tests |
| --- | --- | --- |
| REQ-PKG-002, REQ-AUD-008 | T-301, T-310 | `unit/test_packaging.py`, `unit/test_kokoro_package.py` |
| REQ-AUD-001, 003, REQ-SEC-003 | T-302, T-309 | `unit/tts/test_registry.py`, `cli/test_voices.py` |
| REQ-AUD-002 | T-303 | `unit/tts/test_tone.py` |
| REQ-AUD-006, REQ-FMT-009 | T-304 | `unit/audio/test_narration.py` |
| REQ-TL-006, REQ-AUD-004 | T-305 | `unit/timeline/test_audio_timing.py` |
| REQ-AUD-005, REQ-ENC-004 | T-306, T-311 | `media/test_audio_mix.py`, `e2e/test_phase3_gate.py` |
| REQ-CAP-001…003, REQ-CHK-002 | T-307, T-311 | `unit/captions/test_cues.py`, `e2e/test_phase3_gate.py` |
| REQ-CAP-004 | T-308 | `runtime/test_burned_captions.py` |
| REQ-AUD-007 | T-309 | `cli/test_voices.py`, `mcp/test_audio_tools.py` |

## Execution log
| Date | Task | Note |
| --- | --- | --- |
| 2026-11-28 | Delta | `changes/2026-11-kokoro-plugin` approved by the owner and folded (PRD v1.3, ADR-004, API v1.4) — 9f401a1 |
| 2026-11-28 | T-301 | red e021b7b → green 5e51565 |
| 2026-11-28 | T-302, T-303 | red b04b965 → green 1c8c817; phase 2 `list voices` tests updated for the built-in `tone` engine |
| 2026-11-28 | T-304 | red 6e4d358 → green 6cc8fbf; source-language narration fills missing languages |
| 2026-11-28 | T-305 | red 33db873 → green c66a36b |
| 2026-11-28 | T-306 | red 95a45a9 → green d11d414; narration placed to the sample (`adelay …S`), ducking via `sidechaincompress` |
| 2026-11-28 | T-307 | red 5479332 → green a20604f; W302 in `check` only when a non-cloud engine is installed |
| 2026-11-28 | T-308 | red 9b4333b → green e76538c; test corrected (runtime source mentions the attribute), compile snapshot +2 CSS lines |
| 2026-11-28 | T-309 | red c6bdeb0 → green 8a355e3 |
| 2026-11-28 | T-310 | red 85e01c4 → green 09a12d3; adapter tested with a fake pipeline; real Kokoro test is `engines` in the plugin |
| 2026-11-28 | T-311 | gate cca4366: 4 passed in 19 s (AAC 48 kHz within one frame, cues ≤ 100 ms from words, auto durations, ≥ 6 dB ducking, fade-out) |
| 2026-11-28 | Gate | `tools/traceability.py --phase 3` OK (104 MUST); `specs/SHIPPED_PHASE` = 3 |
