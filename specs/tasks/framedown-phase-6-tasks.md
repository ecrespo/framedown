# Tasks — framedown Phase 6 (content)

### T-601 · Code steps
- [ ] **What:** parse `{steps="a-b,…"}` into `CodeBlock.steps`, `FD-E007`; `code` layout per-line step animations.
- **REQ:** REQ-FMT-013 · **Files:** `src/framedown/parse/elements.py`, `src/framedown/layouts/builtin.py`, `tests/unit/parse/test_code_steps.py`, `tests/runtime/test_code_steps.py` · **Done:** `uv run pytest tests/unit/parse/test_code_steps.py tests/runtime/test_code_steps.py`

### T-602 · Mermaid flowcharts
- [ ] **What:** `framedown/mermaid.py` parser (`FD-E008`) and layered SVG; `mermaid` layout; mermaid elements render as SVG in any layout.
- **REQ:** REQ-FMT-014, REQ-LAY-002 · **Files:** `src/framedown/mermaid.py`, `src/framedown/layouts/`, `tests/unit/test_mermaid.py`, `tests/runtime/test_mermaid_layout.py` · **Done:** `uv run pytest tests/unit/test_mermaid.py tests/runtime/test_mermaid_layout.py`

### T-603 · line and donut charts
- [ ] **What:** SVG charts with stroke reveal ending 1.2 s after the enter lead.
- **REQ:** REQ-LAY-002, REQ-LAY-008 · **Files:** `src/framedown/layouts/charts.py`, templates, `tests/unit/layouts/test_charts.py`, `tests/runtime/test_charts.py` · **Done:** `uv run pytest tests/unit/layouts/test_charts.py tests/runtime/test_charts.py`

### T-604 · quote and split layouts
- [ ] **What:** `quote` (large quote + attribution), `split` (text | visual, `.reverse`).
- **REQ:** REQ-LAY-002 · **Files:** templates, `src/framedown/layouts/builtin.py`, `tests/unit/layouts/test_layouts.py` · **Done:** `uv run pytest tests/unit/layouts/test_layouts.py`

### T-605 · Video elements
- [ ] **What:** attribute validation (`FD-E013`), cached frame extraction, `data-fd-frames` sequence, `video-audio` clip in the mix (not in captions).
- **REQ:** REQ-FMT-011, REQ-RND-008 · **Files:** `src/framedown/parse/elements.py`, `src/framedown/media/video.py`, `src/framedown/api.py`, `src/framedown/audio/mix.py`, `tests/unit/test_video_elements.py`, `tests/media/test_video_clip.py` · **Done:** `uv run pytest tests/unit/test_video_elements.py tests/media/test_video_clip.py`

### T-606 · Ken Burns
- [ ] **What:** `kenburns=in|out|left|right` wrapper and linear transform animation over the visible span.
- **REQ:** REQ-FMT-008 (attribute contract, API A.5) · **Files:** `src/framedown/layouts/`, `src/framedown/timeline/elements.py`, `tests/unit/timeline/test_kenburns.py` · **Done:** `uv run pytest tests/unit/timeline/test_kenburns.py`

### T-607 · Marp import
- [ ] **What:** `framedown/importers/marp.py`, CLI `import marp FILE [-o OUT]`, output validated and confined.
- **REQ:** REQ-CLI-011, REQ-EXP-003 · **Files:** `src/framedown/importers/`, `src/framedown/cli.py`, `tests/unit/test_marp_import.py`, `tests/fixtures/marp_deck.md` · **Done:** `uv run pytest tests/unit/test_marp_import.py`

### T-608 · Marp export
- [ ] **What:** `export --format marp` (CLI, API, MCP): one slide per scene, narration as notes.
- **REQ:** REQ-EXP-004 · **Files:** `src/framedown/export/marp.py`, `tests/unit/export/test_marp.py` · **Done:** `uv run pytest tests/unit/export/test_marp.py`

### T-609 · Plugin guide and skill
- [ ] **What:** `docs/plugins.md` (layouts, themes, TTS, translators, adapters with entry points and examples); skill layout reference lists the new layouts and features.
- **REQ:** REQ-LAY-005, REQ-SKL-002 · **Files:** `docs/plugins.md`, `src/framedown/skills/framedown/references/`, `tests/unit/test_docs.py` · **Done:** `uv run pytest tests/unit/test_docs.py tests/unit/test_skill.py`

### T-610 · Phase 6 gate
- [ ] **What:** e2e checks in plan §4; traceability `--phase 6`; Analyze with 0 critical.
- **REQ:** PRD G6, all Phase 6 MUST · **Files:** `tests/e2e/test_phase6_gate.py`, `tests/fixtures/phase6_demo.md` · **Done:** `uv run pytest -m e2e tests/e2e/test_phase6_gate.py`

## Traceability matrix
| REQ | Tasks | Tests |
| --- | --- | --- |
| REQ-FMT-013 | T-601 | `unit/parse/test_code_steps.py`, `runtime/test_code_steps.py` |
| REQ-FMT-014 | T-602 | `unit/test_mermaid.py` |
| REQ-LAY-002 | T-602, T-603, T-604 | `runtime/test_mermaid_layout.py`, `unit/layouts/test_charts.py`, `unit/layouts/test_layouts.py` |
| REQ-LAY-008 | T-603 | `unit/layouts/test_charts.py`, `runtime/test_charts.py` |
| REQ-FMT-011, REQ-RND-008 | T-605 | `unit/test_video_elements.py`, `media/test_video_clip.py` |
| REQ-CLI-011, REQ-EXP-003 | T-607 | `unit/test_marp_import.py` |
| REQ-EXP-004 | T-608 | `unit/export/test_marp.py` |
| G6 | T-610 | `e2e/test_phase6_gate.py` |

## Execution log
| Date | Task | Note |
| --- | --- | --- |
