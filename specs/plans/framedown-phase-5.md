# framedown — Implementation Plan · Phase 5 · Quality (0.5)

| Field | Value |
| --- | --- |
| Status | Approved (owner pre-approval) |
| Tasks | `specs/tasks/framedown-phase-5-tasks.md` |
| Analyze | `specs/analyze/2026-11-28-phase-5.md` |

## 1. Summary
Deterministic BeginFrame capture on Linux, parallel workers, a live preview server, the
Textual `tui`, and a pinned Docker image that renders the reference fixture.

## 2. Deliverables
| # | Deliverable | REQs |
| --- | --- | --- |
| D5.1 | BeginFrame capture (`capture="auto"`), screenshot fallback | RND-004 |
| D5.2 | `--workers N`: contiguous shards, separate browsers, lossless segments, one final encode | RND-005, PERF-003 |
| D5.3 | `framedown preview` (Starlette + uvicorn + watchfiles, SSE reload) | PRV-001, CLI-010 |
| D5.4 | `framedown tui` (Textual) | CLI-012 |
| D5.5 | Pinned Dockerfile (base image by digest, locked Playwright/Chromium) rendering the reference fixture | PKG-005 |
| D5.6 | Gate (G5) | RND-004, RND-005, PRV-001 |

## 3. Design notes
- **BeginFrame.** Chromium launched with `--deterministic-mode --enable-begin-frame-control
  --run-all-compositor-stages-before-draw --disable-threaded-animation --disable-threaded-scrolling
  --disable-checker-imaging`; after each `seek`, `HeadlessExperimental.beginFrame` with a PNG
  screenshot (spike 2026-11-28: identical SHA-256 across runs on Chromium 159). Falls back to
  `page.screenshot` when the CDP domain is missing or not on Linux; `FRAMEDOWN_CAPTURE` overrides.
- **Workers.** `shards(frames, n)` → contiguous ranges; each shard runs in its own thread with its
  own `BrowserSession` (one Chromium process each) and writes a lossless segment
  (`libx264rgb -qp 0`, `.mkv`); the segments go through the concat demuxer into the normal final
  encoder, so every output format (MP4, WebM, GIF) is supported and the frame count is exact.
  Cancel stops all shards; any failure aborts the others and deletes partial files.
- **Preview.** `GET /` → the HTML player of the current file plus a 12-line `EventSource`
  client; `GET /events` → SSE `reload` when `watchfiles` sees the `.md`, `framedown.toml`,
  `i18n/` or `assets/` change. Bound to `127.0.0.1` by default; no other routes.
- **TUI.** `FramedownApp(path)`: scenes `DataTable`, diagnostics log, bindings `v`, `s`, `r`,
  a `ProgressBar` fed by render progress from a worker thread.
- **Docker.** `FROM python:3.14-slim@sha256:…` in both stages; Chromium comes from the locked
  Playwright version; the docker gate renders `tests/fixtures/reference_demo.md` with `docker run`.

## 4. Phase gate (executable)
```
uv run pytest -m e2e tests/e2e/test_phase5_gate.py -q     # + -m docker for the image
```
Two BeginFrame renders give identical per-frame SHA-256; `--workers 4` gives the same decoded
frames (`framemd5`) as one worker; preview reload arrives < 1 s after a save; the pinned image
renders the reference fixture (840 frames).

## Constitution check
Art. 4 (determinism) strengthened. Art. 7: preview binds to localhost and serves only its two
routes; workers write only to the temporary directory and the confined target.
