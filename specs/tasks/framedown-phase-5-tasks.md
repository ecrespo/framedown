# Tasks — framedown Phase 5 (quality)

### T-501 · BeginFrame capture
- [x] 2026-11-28 **What:** `BrowserSession(capture="auto"|"beginframe"|"screenshot")`, CDP BeginFrame path, fallback, `FRAMEDOWN_CAPTURE`.
- **REQ:** REQ-RND-004 · **Files:** `src/framedown/render/session.py`, `tests/runtime/test_beginframe.py` · **Done:** `uv run pytest tests/runtime/test_beginframe.py`

### T-502 · Parallel workers
- [x] 2026-11-28 **What:** `shards()`, shard threads with own browsers, lossless segments, concat into the final encoder; cancel/failure cleanup.
- **REQ:** REQ-RND-005 · **Files:** `src/framedown/render/workers.py`, `src/framedown/api.py`, `tests/runtime/test_workers.py` · **Done:** `uv run pytest tests/runtime/test_workers.py`

### T-503 · Live preview
- [x] 2026-11-28 **What:** `framedown/preview/server.py` (routes `/`, `/events`), watcher, CLI `preview FILE [--port] [--host]`; exit 3 without the extra.
- **REQ:** REQ-PRV-001, REQ-CLI-010 · **Files:** `src/framedown/preview/`, `tests/unit/test_preview.py` · **Done:** `uv run pytest tests/unit/test_preview.py`

### T-504 · `framedown tui`
- [x] 2026-11-28 **What:** Textual app with scenes, diagnostics, `v`/`s`/`r`, progress bar; exit 3 without the extra.
- **REQ:** REQ-CLI-012 · **Files:** `src/framedown/tui/`, `tests/unit/test_tui.py` · **Done:** `uv run pytest tests/unit/test_tui.py`

### T-505 · Pinned Docker image
- [x] 2026-11-28 **What:** base image by digest, `docker run` renders the reference fixture (docker marker).
- **REQ:** REQ-PKG-005 · **Files:** `Dockerfile`, `tests/unit/test_container.py`, `tests/e2e/test_phase5_docker.py` · **Done:** `uv run pytest tests/unit/test_container.py` and `-m docker`

### T-506 · Workers performance
- [x] 2026-11-28 **What:** perf test: 4 workers ≤ 50 % of one worker on ≥ 8 cores (slow).
- **REQ:** REQ-PERF-003 · **Files:** `tests/perf/test_perf.py` · **Done:** `uv run pytest -m slow tests/perf`

### T-507 · Phase 5 gate
- [x] 2026-11-28 **What:** e2e checks in plan §4.
- **REQ:** PRD G5, REQ-RND-004, REQ-RND-005, REQ-PRV-001 · **Files:** `tests/e2e/test_phase5_gate.py` · **Done:** `uv run pytest -m e2e tests/e2e/test_phase5_gate.py`

## Traceability matrix
| REQ | Tasks | Tests |
| --- | --- | --- |
| REQ-RND-004 | T-501, T-507 | `runtime/test_beginframe.py`, `e2e/test_phase5_gate.py` |
| REQ-RND-005 | T-502, T-507 | `runtime/test_workers.py`, `e2e/test_phase5_gate.py` |
| REQ-PRV-001, REQ-CLI-010 | T-503 | `unit/test_preview.py` |
| REQ-CLI-012 | T-504 | `unit/test_tui.py` |
| REQ-PKG-005 | T-505 | `unit/test_container.py`, `e2e/test_phase5_docker.py` |
| REQ-PERF-003 | T-506 | `perf/test_perf.py` |

## Execution log
| Date | Task | Note |
| --- | --- | --- |
| 2026-11-28 | T-501 | red db3378c → green 6233287; `page.screenshot` hangs under begin-frame control, so pages carry their capture method (`grab_png`) |
| 2026-11-28 | T-502 | red bfb2f2b → green 9711972; 3 workers give the same `framemd5` as one |
| 2026-11-28 | T-503 | red a9777ee → green 038386e |
| 2026-11-28 | T-504 | red a636cd5 → green 977460e; committed with 2 tests failing in the full suite (exit status hidden by a pipe), fixed in 7c90c95 |
| 2026-11-28 | T-505 | red 95b286c → green 698f8c0; `python:3.14-slim-trixie@sha256:f57c4c23…`; docker gate 1 passed in 284 s |
| 2026-11-28 | T-506 | 2ee5b73; 1 worker 40.7 s, 4 workers 18.1 s (44 %) |
| 2026-11-28 | T-507 | 8e68605; 840 BeginFrame hashes identical across runs, 4 workers match 1; 2 passed in 299 s |
| 2026-11-28 | Security | review of phase 5: preview Host check (7793571 → a78e76c), MCP HTTP Host/Origin check (a992d0b → d091c9b), concat path quoting (d3d189a); pip-audit clean |
| 2026-11-28 | Gate | `tools/traceability.py --phase 5` OK (120 MUST); `specs/SHIPPED_PHASE` = 5 |
