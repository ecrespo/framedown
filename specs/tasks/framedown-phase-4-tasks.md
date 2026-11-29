# Tasks — framedown Phase 4 (multilingual)

### T-401 · Translation catalog
- [ ] **What:** `framedown/i18n/catalog.py`: translatable entries, `i18n/<lang>.yaml` load/save, merge with `stale:`.
- **REQ:** REQ-I18N-001 · **Files:** `src/framedown/i18n/`, `tests/unit/i18n/test_catalog.py` · **Done:** `uv run pytest tests/unit/i18n/test_catalog.py`

### T-402 · Translators
- [ ] **What:** `Translator` protocol, registry with cloud guard, `command` translator (argv, JSON stdin/stdout, timeout).
- **REQ:** REQ-I18N-006, REQ-SEC-003 · **Files:** `src/framedown/i18n/translators.py`, `tests/unit/i18n/test_translators.py` · **Done:** `uv run pytest tests/unit/i18n/test_translators.py`

### T-403 · `translate`
- [ ] **What:** `framedown.translate(video, to, engine)` fills empty and stale machine entries, keeps human/edited ones; CLI `translate --to`.
- **REQ:** REQ-I18N-002, REQ-CLI-009 · **Files:** `src/framedown/i18n/translate.py`, `src/framedown/cli.py`, `tests/unit/i18n/test_translate.py`, `tests/cli/test_translate.py` · **Done:** `uv run pytest tests/unit/i18n/test_translate.py tests/cli/test_translate.py`

### T-404 · Localized video
- [ ] **What:** apply a catalog to a `Video` copy (texts, inline HTML, narration, lang); `FD-W401`; voices per language.
- **REQ:** REQ-I18N-003 · **Files:** `src/framedown/i18n/apply.py`, `tests/unit/i18n/test_apply.py` · **Done:** `uv run pytest tests/unit/i18n/test_apply.py`

### T-405 · Multi-language render (files) and `sync: longest`
- [ ] **What:** `render(langs, mode)`; `<stem>.<lang>.<ext>`; `sync: longest` durations; `FD-E401`; CLI `--lang L,L --mode`.
- **REQ:** REQ-I18N-004, REQ-I18N-005, REQ-TL-007, REQ-CLI-009 · **Files:** `src/framedown/api.py`, `tests/unit/test_multilang.py` · **Done:** `uv run pytest tests/unit/test_multilang.py`

### T-406 · `tracks` mode
- [ ] **What:** one video stream + per-language audio and subtitle streams with ISO 639-2 tags.
- **REQ:** REQ-ENC-005, REQ-I18N-004 · **Files:** `src/framedown/audio/mix.py`, `tests/media/test_tracks.py` · **Done:** `uv run pytest tests/media/test_tracks.py`

### T-407 · MCP translation
- [ ] **What:** MCP `translate` returns pending entries; `apply_translations`; `render` accepts `lang` lists and `mode`; skill reference updated.
- **REQ:** REQ-MCP-007, REQ-MCP-001 · **Files:** `src/framedown/mcp/server.py`, `tests/mcp/test_translate.py` · **Done:** `uv run pytest tests/mcp/test_translate.py`

### T-408 · Phase 4 gate
- [ ] **What:** e2e: translate via `command`, render files and tracks; checks in plan §4.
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
