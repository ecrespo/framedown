# Tasks — framedown Phase 2b (container)

### T-251 · Phase labels in traceability
- [ ] **What:** `tools/traceability.py` parses phases `N` and `Nx` (`2b` between 2 and 3); `--phase 2b`; CI reads `specs/SHIPPED_PHASE` unchanged.
- **REQ:** constitution Art. 2 (tooling)
- **Files:** `tools/traceability.py`, `tests/unit/test_traceability.py`
- **Depends:** — · **Done:** `uv run pytest tests/unit/test_traceability.py`

### T-252 · Dockerfile [P]
- [ ] **What:** multi-stage `Dockerfile` (uv locked install with `mcp` extra, ffmpeg, Chromium headless shell, non-root `framedown` with `UID`/`GID` args, `WORKDIR /work`, `EXPOSE 8000`, default `framedown mcp --http …`), `.dockerignore`.
- **REQ:** REQ-CTR-001, REQ-CTR-004
- **Files:** `Dockerfile`, `.dockerignore`, `tests/unit/test_container.py`
- **Depends:** — · **Done:** `uv run pytest tests/unit/test_container.py -k dockerfile`

### T-253 · docker-compose [P]
- [ ] **What:** `docker-compose.yml` — service `framedown-mcp`, build args, `127.0.0.1:${FRAMEDOWN_PORT:-8000}:8000`, `${FRAMEDOWN_WORKDIR:-./work}:/work`, healthcheck (socket probe), `restart: unless-stopped`.
- **REQ:** REQ-CTR-002, REQ-CTR-005
- **Files:** `docker-compose.yml`, `tests/unit/test_container.py`
- **Depends:** T-252 · **Done:** `uv run pytest tests/unit/test_container.py -k compose`

### T-254 · Phase 2b gate
- [ ] **What:** e2e (`docker` marker): build, compose up, healthy, MCP over HTTP init/validate/render draft, file ownership; stdio through `docker run -i`.
- **REQ:** REQ-CTR-003, REQ-CTR-004, REQ-CTR-005
- **Files:** `tests/e2e/test_phase2b_gate.py`, `pyproject.toml` (marker)
- **Depends:** T-252, T-253 · **Done:** `uv run pytest -m docker tests/e2e/test_phase2b_gate.py`

### T-255 · CI and docs
- [ ] **What:** CI job `docker` (build image + gate on Linux); README "Docker" section.
- **REQ:** REQ-CTR-001, REQ-CTR-002
- **Files:** `.github/workflows/ci.yml`, `README.md`, `tests/unit/test_workflows.py`
- **Depends:** T-254 · **Done:** `uv run pytest tests/unit/test_workflows.py`

## Traceability matrix
| REQ | Tasks | Tests |
| --- | --- | --- |
| REQ-CTR-001 | T-252, T-255 | `unit/test_container.py::test_dockerfile_*`, `e2e/test_phase2b_gate.py` |
| REQ-CTR-002 | T-253 | `unit/test_container.py::test_compose_*` |
| REQ-CTR-003 | T-254 | `e2e/test_phase2b_gate.py::test_compose_http_render` |
| REQ-CTR-004 | T-252, T-254 | `e2e/test_phase2b_gate.py::test_stdio_docker_run` |
| REQ-CTR-005 | T-253, T-254 | `unit/test_container.py::test_compose_healthcheck`, `e2e/test_phase2b_gate.py` |

## Execution log
| Date | Task | Note |
| --- | --- | --- |
