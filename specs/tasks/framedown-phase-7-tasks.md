# Tasks — framedown Phase 7 (docs)

### T-701 · User guide
- [x] 2026-11-29 **What:** `docs/guide.md` with the sections of REQ-DOC-001; commands/options and full video snippets checked.
- **REQ:** REQ-DOC-001, REQ-DOC-002 · **Files:** `docs/guide.md`, `tests/unit/test_guide.py` · **Done:** `uv run pytest tests/unit/test_guide.py`

### T-702 · Examples harness and index
- [x] 2026-11-29 **What:** discover `examples/*/video.md`; validate + check clean; paths confined; `examples/README.md` lists each with its render command.
- **REQ:** REQ-DOC-003 · **Files:** `examples/README.md`, `tests/unit/test_examples.py` · **Done:** `uv run pytest tests/unit/test_examples.py`

### T-703 · framedown tour
- [x] 2026-11-29 **What:** `examples/01-framedown-tour/` narrated tour (install, write, validate/snapshot, render, captions, languages), `i18n/es.yaml` complete.
- **REQ:** REQ-DOC-004 · **Files:** `examples/01-framedown-tour/`, `tests/unit/test_examples.py` · **Done:** `uv run pytest tests/unit/test_examples.py`

### T-704 · Feature showcase and multilingual tracks
- [x] 2026-11-29 **What:** `examples/02-feature-showcase/` and `examples/03-multilingual-tracks/`; examples together cover every layout, code steps, Mermaid, Ken Burns, burned captions, `tracks`.
- **REQ:** REQ-DOC-006 · **Files:** `examples/02-feature-showcase/`, `examples/03-multilingual-tracks/`, `tests/unit/test_examples.py` · **Done:** `uv run pytest tests/unit/test_examples.py`

### T-705 · Marp deck and README links
- [x] 2026-11-29 **What:** `examples/04-marp-deck/deck.md` imports to a valid video; README links the guide and examples.
- **REQ:** REQ-DOC-005, REQ-EXP-005 · **Files:** `examples/04-marp-deck/`, `README.md`, `src/framedown/importers/marp.py`, `tests/unit/test_examples.py`, `tests/unit/test_marp_import.py` · **Done:** `uv run pytest tests/unit/test_examples.py`

### T-706 · Phase 7 gate
- [ ] **What:** e2e checks in plan §4; traceability `--phase 7`; Analyze with 0 critical.
- **REQ:** all Phase 7 MUST · **Files:** `tests/e2e/test_phase7_gate.py` · **Done:** `uv run pytest -m e2e tests/e2e/test_phase7_gate.py`

## Traceability matrix
| REQ | Tasks | Tests |
| --- | --- | --- |
| REQ-DOC-001, REQ-DOC-002 | T-701 | `unit/test_guide.py` |
| REQ-DOC-003 | T-702 | `unit/test_examples.py` |
| REQ-DOC-004 | T-703, T-706 | `unit/test_examples.py`, `e2e/test_phase7_gate.py` |
| REQ-DOC-005 | T-705, T-706 | `unit/test_examples.py`, `e2e/test_phase7_gate.py` |
| REQ-EXP-005 | T-705 | `unit/test_marp_import.py` |
| REQ-DOC-006 | T-704 | `unit/test_examples.py` |

## Execution log
| Date | Task | Note |
| --- | --- | --- |
| 2026-11-29 | Delta | `changes/2026-11-guide-examples` folded into PRD v1.5 |
