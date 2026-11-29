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

### T-707 · Agent skills (Claude Code, Claude Desktop, general)
- [x] 2026-11-29 **What:** `skills/{claude-code,claude-desktop,general}/framedown/` with host-specific `SKILL.md`, shared references, `skills/claude-desktop/framedown.zip`, `tools/build_skills.py [--check]`, `skills/README.md`.
- **REQ:** REQ-SKL-005, REQ-SKL-006, REQ-SKL-007 · **Files:** `skills/`, `tools/build_skills.py`, `tests/unit/test_skill_variants.py` · **Done:** `uv run pytest tests/unit/test_skill_variants.py`

### T-708 · Release 0.1.0 (delta `changes/2026-11-release-0.1.0`)
- [x] 2026-11-29 **What:** both packages at 0.1.0; plugin requires `framedown>=0.1.0`; `CHANGELOG.md`; the release workflow builds and publishes both and checks the tag against both versions.
- **REQ:** REQ-PKG-006, REQ-PKG-007 · **Files:** `pyproject.toml`, `plugins/framedown-kokoro/pyproject.toml`, `CHANGELOG.md`, `.github/workflows/release.yml`, `tests/unit/test_release.py`, `tests/unit/test_workflows.py` · **Done:** `uv run pytest tests/unit/test_release.py tests/unit/test_workflows.py`

### T-706 · Phase 7 gate
- [x] 2026-11-29 **What:** e2e checks in plan §4; traceability `--phase 7`; Analyze with 0 critical.
- **REQ:** all Phase 7 MUST · **Files:** `tests/e2e/test_phase7_gate.py` · **Done:** `uv run pytest -m e2e tests/e2e/test_phase7_gate.py`

## Traceability matrix
| REQ | Tasks | Tests |
| --- | --- | --- |
| REQ-DOC-001, REQ-DOC-002 | T-701 | `unit/test_guide.py` |
| REQ-DOC-003 | T-702 | `unit/test_examples.py` |
| REQ-DOC-004 | T-703, T-706 | `unit/test_examples.py`, `e2e/test_phase7_gate.py` |
| REQ-DOC-005 | T-705, T-706 | `unit/test_examples.py`, `e2e/test_phase7_gate.py` |
| REQ-EXP-005 | T-705 | `unit/test_marp_import.py` |
| REQ-SKL-005, REQ-SKL-006, REQ-SKL-007 | T-707 | `unit/test_skill_variants.py` |
| REQ-DOC-006 | T-704 | `unit/test_examples.py` |
| REQ-PKG-006, REQ-PKG-007 | T-708 | `unit/test_workflows.py`, `unit/test_release.py` |

## Execution log
| Date | Task | Note |
| --- | --- | --- |
| 2026-11-29 | Delta | `changes/2026-11-guide-examples` folded into PRD v1.5 |
| 2026-11-29 | T-701 | red 567c15f → green fe07d83 |
| 2026-11-29 | T-702 | red 9ecaec9 → green b2e952f; fixes found writing the tour: FD-W202 on narrated auto scenes (e24289c → af8c163), Mermaid source counted as words (fdb9daf → c54acdb) |
| 2026-11-29 | T-703 | red d380b34 → green bbb7a3f |
| 2026-11-29 | T-704 | red 9550616 → green 59118d9; burned captions moved from the tracks example to the showcase (tracks frames use the source language) |
| 2026-11-29 | T-705 | red 83662dc → green bf19a13; REQ-EXP-005 added to the delta: imported slides with notes get `duration: auto` (594921b → fdf0bd5; phase 6 gate adjusted 340f48d) |
| 2026-11-29 | T-706 | red 0649ce4 (render did not create the output folder) → fix 954aedd; 3 passed in 5 min |
| 2026-11-29 | T-706 | rendered examples showed two bugs: media/Ken Burns images covered 60 % of the frame (db489a1 → 3cc856c) and punctuation tokens spaced in captions (4fb35ca → 7e7e309) |
| 2026-11-29 | T-707 | owner request (skills for Claude Code, Claude Desktop + zip, general): delta amended with REQ-SKL-005…007; red 7718194 → green dc83efe |
| 2026-11-29 | Examples | owner feedback "los ejemplos 2 en adelante los veo cortos": showcase, water cycle and Marp deck lengthened (e505c8d) |
| 2026-11-29 | T-706 | lengthened renders showed re-wrapped 42-character burned captions and code ligatures (`<!--` as an arrow): fixed with tests first (8df3c2e) |
| 2026-11-29 | T-703 | owner request: the tour shows the skill with Claude Code and Claude Desktop (two scenes, Spanish catalog regenerated); REQ-DOC-004 updated |
| 2026-11-29 | T-708 | owner approval to release: delta 2026-11-release-0.1.0 (PRD v1.6, REQ-PKG-007); red 51b7188 → green 03e186c; separate publish environments red → green b0f6fff |
| 2026-11-29 | Gate | slow/e2e 22/22 (perf 95.8 s after A7-12); fast suite green; traceability --phase 7 OK |
| 2026-11-29 | Security | review of phase 7 (Analyze): confined mkdir, Mermaid parsed after validate, constant importer directive, generated assets, skill build writes only under skills/; release publishes through OIDC Trusted Publishing only (no tokens), one environment per PyPI project, tag checked against both versions; Bandit, Gitleaks, pip-audit clean |
| 2026-11-29 | Gate | fast suite 516 passed; slow/e2e (`(slow or e2e) and not docker`) 21 passed + phase 6 Marp test fixed and re-run; `tools/traceability.py --phase 7` OK (133 MUST); `specs/SHIPPED_PHASE` = 7 |
| 2026-11-29 | Videos | the four examples rendered with Kokoro into `examples/*/out/` (git-ignored) |
