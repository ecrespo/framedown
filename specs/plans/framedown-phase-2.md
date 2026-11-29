# framedown — Implementation Plan · Phase 2 · Agents (0.2)

| Field | Value |
| --- | --- |
| Status | Approved (owner pre-approval, 2026-11-28: "all phases, no approval stops") |
| Tasks | `specs/tasks/framedown-phase-2-tasks.md` |
| Analyze | `specs/analyze/2026-11-28-phase-2.md` |

## 1. Summary
Make framedown drivable by agents with zero human edits: a background render-job manager
with cancellation, the `check` command (content-density, missing-file and overflow findings),
`export` to HyperFrames and to a standalone HTML player, `init` and `list`, the agent skill and
`skills install`, and the FastMCP server (`framedown mcp`, stdio and streamable HTTP) with
tools, resources, prompts and progress notifications.

## 2. Prerequisites
Phase 1 shipped (`specs/SHIPPED_PHASE` = 1). `fastmcp` 4.x installed through the `mcp` extra
(Apache-2.0; license gate green).

## 3. Deliverables
| # | Deliverable | REQs |
| --- | --- | --- |
| D2.1 | `jobs.py`: `RenderJob` state machine, `JobManager` (thread per job, cancel ≤ 2 s, partial output removed) | RND-009, MCP-002, MCP-003 |
| D2.2 | `draft` quality renders at half resolution (API §B preset) | CLI-003 |
| D2.3 | `check/`: static rules W102, W103, E012 (media + music) and browser rule W104; `--strict` | CHK-001, 003, 004, 005 |
| D2.4 | `export/html.py`: standalone player (play/pause, scrubber) on the same runtime | EXP-002 |
| D2.5 | `export/hyperframes.py`: composition root + one clip per scene | EXP-001 |
| D2.6 | `init` templates (`explainer`), `list layouts|themes|voices` | CLI-007 |
| D2.7 | `skills/framedown/` (SKILL.md, references, ≥ 3 recipes) + `skills install` | SKL-001…004 |
| D2.8 | `mcp/server.py`: 14 tools, root confinement, `lang` argument | MCP-001, 005, 008 |
| D2.9 | MCP render jobs + progress notifications + cancel | MCP-002, 003 |
| D2.10 | MCP resources and prompts | MCP-004 |
| D2.11 | `framedown mcp` (stdio, `--http`) | MCP-006 |
| D2.12 | Phase gate: MCP client loop validate → plan → snapshot → render | G2 |

## 4. Design notes
- **Jobs.** One `threading.Thread` per job (Playwright's sync API needs its own thread); the
  job keeps a `threading.Event` that `capture_frames` polls between frames. Cancellation
  aborts the encoder (kills ffmpeg, deletes the partial file). The MCP layer forwards
  progress through `session.send_progress_notification` with the token of the `render`
  request, scheduled on the server's event loop with `asyncio.run_coroutine_threadsafe`.
- **Not-yet-available engines.** `translate`, `tts_preview` and `list_voices` are registered
  now (REQ-MCP-001). Until Phase 3/4 installs engines, `list_voices` returns `[]` and the other
  two return a dependency tool error (`DependencyError`, CLI exit 3) —
  the same behaviour a user without any TTS/translator plugin gets later.
- **HyperFrames export.** HyperFrames seeks WAAPI animations natively (`document.getAnimations()`
  → `currentTime`). The exporter reuses the compiled page: the stage becomes the composition
  root (`data-composition-id="framedown"`, width, height, duration, fps); every scene section
  becomes a direct-child clip (`class="clip"`, `id`, `data-start` = scene start,
  `data-duration` = visible window = `visible_end − start`, so the outgoing scene stays visible
  during the next transition; `data-track-index` alternates 1/2 because those windows overlap).
  The timeline JSON carries `"host": "hyperframes"`, which tells the runtime to leave scene
  visibility to the host. Assets stay inlined as data URLs; `assets/` holds copies of the
  referenced files for editing.
- **HTML export.** Same page plus a small player script (play/pause button, range scrubber)
  that drives `__fd.seek` from `requestAnimationFrame`. The player is outside the render
  runtime, so the runtime's determinism rules (REQ-RT-003) still hold for `fd.js`.
- **`check --render`.** W104 compares `scrollWidth/scrollHeight` with `clientWidth/clientHeight`
  of every `[data-fd-id]` element at the last frame of its scene (> 2 px).

## 5. Phase gate (executable)
```
uv run pytest -m e2e tests/e2e/test_phase2_gate.py -q
```
A FastMCP client connected over stdio to `framedown mcp --root <tmp>` writes nothing by hand:
`init` → `validate` → `plan` → `check` → `snapshot` (image content returned) → `render`
(draft) → `render_status` until `done` → ffprobe the output.

## 6. Risks and rollback
| Risk | Mitigation |
| --- | --- |
| FastMCP 4.x API drift | Pin `fastmcp>=4.2,<5`; tests use the in-memory `Client(server)` |
| Progress notifications after the tool returns are ignored by some clients | `render_status` is the source of truth; notifications are best effort |
| HyperFrames runtime changes | Export validated structurally (attributes, timing); no Node in CI |
Rollback: per-task commit pairs.

## Constitution check
Art. 7: every MCP path goes through `confine`; the HTTP transport binds to 127.0.0.1 by default.
Art. 3: fastmcp is Apache-2.0. Art. 4: the HTML player lives outside `fd.js`.
