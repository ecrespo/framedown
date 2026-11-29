# Tasks — framedown Phase 4 (multilingual)

### T-401 · Translation catalog
- [x] 2026-11-28 **What:** `framedown/i18n/catalog.py`: translatable entries, `i18n/<lang>.yaml` load/save, merge with `stale:`.
- **REQ:** REQ-I18N-001 · **Files:** `src/framedown/i18n/`, `tests/unit/i18n/test_catalog.py` · **Done:** `uv run pytest tests/unit/i18n/test_catalog.py`

### T-402 · Translators
- [x] 2026-11-28 **What:** `Translator` protocol, registry with cloud guard, `command` translator (argv, JSON stdin/stdout, timeout).
- **REQ:** REQ-I18N-006, REQ-SEC-003 · **Files:** `src/framedown/i18n/translators.py`, `tests/unit/i18n/test_translators.py` · **Done:** `uv run pytest tests/unit/i18n/test_translators.py`

### T-403 · `translate`
- [x] 2026-11-28 **What:** `framedown.translate(video, to, engine)` fills empty and stale machine entries, keeps human/edited ones; CLI `translate --to`.
- **REQ:** REQ-I18N-002, REQ-CLI-009 · **Files:** `src/framedown/i18n/translate.py`, `src/framedown/cli.py`, `tests/unit/i18n/test_translate.py`, `tests/cli/test_translate.py` · **Done:** `uv run pytest tests/unit/i18n/test_translate.py tests/cli/test_translate.py`

### T-404 · Localized video
- [x] 2026-11-28 **What:** apply a catalog to a `Video` copy (texts, inline HTML, narration, lang); `FD-W401`; voices per language.
- **REQ:** REQ-I18N-003 · **Files:** `src/framedown/i18n/apply.py`, `tests/unit/i18n/test_apply.py` · **Done:** `uv run pytest tests/unit/i18n/test_apply.py`

### T-405 · Multi-language render (files) and `sync: longest`
- [x] 2026-11-28 **What:** `render(langs, mode)`; `<stem>.<lang>.<ext>`; `sync: longest` durations; `FD-E401`; CLI `--lang L,L --mode`.
- **REQ:** REQ-I18N-004, REQ-I18N-005, REQ-TL-007, REQ-CLI-009 · **Files:** `src/framedown/api.py`, `tests/unit/test_multilang.py` · **Done:** `uv run pytest tests/unit/test_multilang.py`

### T-406 · `tracks` mode
- [x] 2026-11-28 **What:** one video stream + per-language audio and subtitle streams with ISO 639-2 tags.
- **REQ:** REQ-ENC-005, REQ-I18N-004 · **Files:** `src/framedown/audio/mix.py`, `tests/media/test_tracks.py` · **Done:** `uv run pytest tests/media/test_tracks.py`

### T-407 · MCP translation
- [x] 2026-11-28 **What:** MCP `translate` returns pending entries; `apply_translations`; `render` accepts `lang` lists and `mode`; skill reference updated.
- **REQ:** REQ-MCP-007, REQ-MCP-001 · **Files:** `src/framedown/mcp/server.py`, `tests/mcp/test_translate.py` · **Done:** `uv run pytest tests/mcp/test_translate.py`

### T-408 · Phase 4 gate
- [x] 2026-11-28 **What:** e2e: translate via `command`, render files and tracks; checks in plan §4.
- **REQ:** PRD G4, REQ-ENC-005, REQ-I18N-002, REQ-I18N-004 · **Files:** `tests/e2e/test_phase4_gate.py`, `tests/fixtures/multilingual.md` · **Done:** `uv run pytest -m e2e tests/e2e/test_phase4_gate.py`

## Traceability matrix
| REQ | Tasks | Tests |
| --- | --- | --- |
| REQ-I18N-001 | T-401 | `unit/i18n/test_catalog.py` |
| REQ-I18N-006, REQ-SEC-003 | T-402 | `unit/i18n/test_translators.py` |
| REQ-I18N-002, REQ-CLI-009 | T-403, T-405, T-408 | `unit/i18n/test_translate.py`, `cli/test_translate.py`, `e2e/test_phase4_gate.py` |
| REQ-I18N-003 | T-404 | `unit/i18n/test_apply.py` |
| REQ-I18N-004, 005, REQ-TL-007 | T-405, T-406 | `unit/test_multilang.py`, `media/test_tracks.py` |
| REQ-ENC-005 | T-406, T-408 | `media/test_tracks.py`, `e2e/test_phase4_gate.py` |
| REQ-MCP-007, REQ-MCP-001 | T-407 | `mcp/test_translate.py`, `mcp/test_tools.py` |

## Execution log
| Date | Task | Note |
| --- | --- | --- |
| 2026-11-28 | Delta | `changes/2026-11-mcp-agent-translation` approved by the owner (sampling deprecated, SEP-2577) — 83f1891; `changes/2026-11-translator-errors` (FD-E402) |
| 2026-11-28 | A4-4 | front-matter `tts` honoured: red 57185c5 → fix 421734d |
| 2026-11-28 | T-401 | red c7060d7 → green 1845b5d; fixture used a decimal comma in a chart table (FD-E006) |
| 2026-11-28 | T-402 | red 4803872 → green 2a1b7d1 |
| 2026-11-28 | T-403 | red 46e8db0 → green c2c1d92; CLI errors now print `FD-Exxx` |
| 2026-11-28 | T-404 | red 73ae36d → green 8ad7690; test ids and message index corrected |
| 2026-11-28 | T-405 | red 468bee6 → green d805833; `render` restructured around per-language plans |
| 2026-11-28 | T-406 | red d312971 → green 8eb02ed (+ tracks render test) |
| 2026-11-28 | T-407 | red eac402a → green df275b6; phase 2 tests updated (translate behaviour, 15 tools) |
| 2026-11-28 | T-408 | red d84216b → green 4de9bf1 (`snapshot --lang` was in API §B but missing); 3 passed in 31 s |
| 2026-11-28 | Gate | `tools/traceability.py --phase 4` OK (114 MUST); `specs/SHIPPED_PHASE` = 4 |
