# framedown — Implementation Plan · Phase 1 · Core (0.1)

| Field | Value |
| --- | --- |
| Status | Approved (owner pre-approval) |
| Tasks | `specs/tasks/framedown-phase-1-tasks.md` |

## 1. Summary
End-to-end, Python-only path from Markdown to MP4: models → parser → timeline → layouts +
`midnight` theme → compiled HTML with the WAAPI runtime → Playwright screenshot capture →
ffmpeg encode, exposed through `framedown.load/plan/snapshot/render` and the CLI commands
`validate`, `plan`, `render`, `snapshot`, `schema`, `install`, `doctor`.

## 2. Prerequisites
Phase 0 merged into the working branch; Chromium headless shell (`framedown install`); ffmpeg on PATH.

## 3. Deliverables
| # | Deliverable | REQs |
| --- | --- | --- |
| D1.1 | `spec/` models, diagnostics, errors, JSON Schema | PARSE-001, PARSE-004, FMT-001, FMT-017 |
| D1.2 | `parse/` front matter, scenes, directives, attributes, elements | FMT-002…008, 010, 012, 015, 016, 018, 019, PARSE-002, 003, 005 |
| D1.3 | `timeline/` | TL-001…005, TL-008 |
| D1.4 | `plugins.py`, `themes/midnight`, fonts, `layouts/` (6) | LAY-001, 003…007, 009 |
| D1.5 | `compile/` + `runtime/fd.js` | RT-001…008, SEC-004 |
| D1.6 | `security.py`, `config.py` | SEC-001, SEC-002 |
| D1.7 | `render/` (session, network guard, screenshot, snapshot, progress) | RND-001…003, 006, 007 |
| D1.8 | `encode/` | ENC-001…003, 006 |
| D1.9 | Python API + CLI | CLI-002…006, 008 |
| D1.10 | Golden frames + phase gate | Art. 4, Phase-1 gate |

## 4. Phase gate (executable)
```
uv run pytest -m e2e tests/e2e/test_phase1_gate.py -q
```
Renders `tests/fixtures/reference_demo.md` with `framedown render` (CliRunner), then asserts
with `ffprobe`: one H.264 video stream, 1920×1080, `r_frame_rate` 30/1, duration 28.0 s ± 1/30 s,
840 frames. Only Python (plus ffmpeg) is used; no Node.

## 5. Risks and rollback
| Risk | Mitigation |
| --- | --- |
| Screenshot throughput too slow for the gate | PNG pipe; measured in REQ-PERF-002; draft quality for iteration |
| Golden frames flaky across font hinting | Fonts embedded; Chromium flags `--font-render-hinting=none`; SSIM ≥ 0.98 |
| Inline Markdown in headings (code spans) breaks attribute parsing | attributes only match a trailing `{…}` with `key=`/`.`/`#` tokens |
Rollback: each task is an isolated commit pair; revert per task.

## Constitution check
Art. 4 is implemented by D1.3/D1.5/D1.7; Art. 7 by D1.6 and the network guard; Art. 3 by OFL fonts in `NOTICE`.
