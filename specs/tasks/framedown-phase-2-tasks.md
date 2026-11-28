# Tasks — framedown Phase 2

Conventions as in Phase 0/1. Batches: T-201…T-205, then T-206…T-212.

### T-201 · Render jobs and cancellation
- [ ] **What:** `framedown/jobs.py` — `RenderJob` (data model §2.8), `JobManager.submit/status/cancel`, a thread per job, cancel ≤ 2 s, terminal states frozen, partial output deleted.
- **REQ:** REQ-RND-009, REQ-MCP-002, REQ-MCP-003
- **Files:** `src/framedown/jobs.py`, `tests/unit/test_jobs.py`
- **Depends:** — · **Done:** `uv run pytest tests/unit/test_jobs.py`

### T-202 · Draft at half resolution [P]
- [ ] **What:** `quality="draft"` renders at half width/height (rounded to even), as API §B states.
- **REQ:** REQ-CLI-003
- **Files:** `src/framedown/api.py`, `tests/unit/test_api.py`
- **Depends:** — · **Done:** `uv run pytest tests/unit/test_api.py -k draft`

### T-203 · `check`
- [ ] **What:** `framedown/check/` static rules (W102 words, W103 narration rate, E012 media/music files) and the browser rule W104; `api.check(video, strict, render)`; CLI `check FILE --strict --json --render`.
- **REQ:** REQ-CHK-001, REQ-CHK-003, REQ-CHK-004, REQ-CHK-005
- **Files:** `src/framedown/check/`, `tests/unit/check/test_rules.py`, `tests/runtime/test_overflow.py`, `tests/cli/test_check.py`
- **Depends:** — · **Done:** `uv run pytest tests/unit/check tests/runtime/test_overflow.py tests/cli/test_check.py`

### T-204 · HTML export [P]
- [ ] **What:** `export/html.py`: compiled page + player (play/pause, scrubber) using `__fd.seek`.
- **REQ:** REQ-EXP-002
- **Files:** `src/framedown/export/`, `tests/runtime/test_export_html.py`
- **Depends:** — · **Done:** `uv run pytest tests/runtime/test_export_html.py`

### T-205 · HyperFrames export
- [ ] **What:** `export/hyperframes.py`: composition root, one clip per scene (start, visible window, alternating tracks), runtime `host: hyperframes`, `assets/` copies; CLI `export FILE --format hyperframes|html -o DIR`.
- **REQ:** REQ-EXP-001
- **Files:** `src/framedown/export/hyperframes.py`, `src/framedown/runtime/fd.js`, `tests/unit/export/test_hyperframes.py`, `tests/runtime/test_export_hyperframes.py`
- **Depends:** T-204 · **Done:** `uv run pytest tests/unit/export tests/runtime/test_export_hyperframes.py`

### T-206 · `init` and `list`
- [ ] **What:** templates (`explainer`) under `framedown/templates/`; `api.init(dir, template, force)`; CLI `init`, `list layouts|themes|voices [--json]`.
- **REQ:** REQ-CLI-007
- **Files:** `src/framedown/templates/`, `src/framedown/api.py`, `src/framedown/cli.py`, `tests/cli/test_init_list.py`
- **Depends:** — · **Done:** `uv run pytest tests/cli/test_init_list.py`

### T-207 · Agent skill and `skills install`
- [ ] **What:** `framedown/skills/framedown/` (SKILL.md, references, ≥ 3 recipes); `skills install --dest --force`; test that every cited command / MCP tool exists.
- **REQ:** REQ-SKL-001, REQ-SKL-002, REQ-SKL-003, REQ-SKL-004
- **Files:** `src/framedown/skills/`, `tests/unit/test_skill.py`, `tests/cli/test_skills_install.py`
- **Depends:** T-208 · **Done:** `uv run pytest tests/unit/test_skill.py tests/cli/test_skills_install.py`

### T-208 · MCP tools
- [ ] **What:** `framedown/mcp/server.py` with the 14 tools, root confinement (`FD-E500`), error text `FD-Exxx: …`, `lang` argument, snapshot image content.
- **REQ:** REQ-MCP-001, REQ-MCP-005, REQ-MCP-008
- **Files:** `src/framedown/mcp/`, `tests/mcp/test_tools.py`
- **Depends:** T-201, T-203…T-206 · **Done:** `uv run pytest tests/mcp/test_tools.py`

### T-209 · MCP render jobs and progress
- [ ] **What:** `render` returns `job_id` < 1 s; progress notifications with the request's token; `render_status`, `cancel_render`.
- **REQ:** REQ-MCP-002, REQ-MCP-003
- **Files:** `src/framedown/mcp/server.py`, `tests/mcp/test_jobs.py`
- **Depends:** T-208 · **Done:** `uv run pytest tests/mcp/test_jobs.py`

### T-210 · MCP resources and prompts
- [ ] **What:** `framedown://spec`, `layouts/{name}`, `themes/{name}`, `examples/{name}`; prompts `video_from_topic`, `video_from_document`, `video_from_marp`.
- **REQ:** REQ-MCP-004
- **Files:** `src/framedown/mcp/`, `src/framedown/examples/`, `tests/mcp/test_resources.py`
- **Depends:** T-208 · **Done:** `uv run pytest tests/mcp/test_resources.py`

### T-211 · `framedown mcp` transports
- [ ] **What:** CLI `mcp [--http --host --port --root]`; stdio and streamable HTTP.
- **REQ:** REQ-MCP-006
- **Files:** `src/framedown/cli.py`, `tests/mcp/test_transports.py`
- **Depends:** T-208 · **Done:** `uv run pytest tests/mcp/test_transports.py`

### T-212 · Phase 2 gate
- [ ] **What:** e2e MCP client loop over stdio with zero hand edits.
- **REQ:** PRD G2
- **Files:** `tests/e2e/test_phase2_gate.py`
- **Depends:** T-201…T-211 · **Done:** `uv run pytest -m e2e tests/e2e/test_phase2_gate.py`

## Traceability matrix

| REQ | Tasks | Tests |
| --- | --- | --- |
| REQ-RND-009 | T-201 | `unit/test_jobs.py` |
| REQ-CLI-003 (draft preset) | T-202 | `unit/test_api.py::test_draft_half_resolution` |
| REQ-CHK-001, 003, 004, 005 | T-203 | `unit/check/test_rules.py`, `runtime/test_overflow.py`, `cli/test_check.py` |
| REQ-EXP-002 | T-204 | `runtime/test_export_html.py` |
| REQ-EXP-001 | T-205 | `unit/export/test_hyperframes.py`, `runtime/test_export_hyperframes.py` |
| REQ-CLI-007 | T-206 (+ T-203, T-205, T-207) | `cli/test_init_list.py`, `cli/test_check.py`, `cli/test_skills_install.py` |
| REQ-SKL-001…004 | T-207 | `unit/test_skill.py`, `cli/test_skills_install.py` |
| REQ-MCP-001, 005, 008 | T-208 | `mcp/test_tools.py` |
| REQ-MCP-002, 003 | T-201, T-209 | `unit/test_jobs.py`, `mcp/test_jobs.py` |
| REQ-MCP-004 | T-210 | `mcp/test_resources.py` |
| REQ-MCP-006 | T-211 | `mcp/test_transports.py` |

## Execution log
| Date | Task | Note |
| --- | --- | --- |
