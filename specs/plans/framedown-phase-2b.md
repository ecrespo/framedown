# framedown — Implementation Plan · Phase 2b · Container (0.2.x)

| Field | Value |
| --- | --- |
| Status | Approved (owner request 2026-11-28) |
| Delta | `changes/2026-11-mcp-container` |
| Tasks | `specs/tasks/framedown-phase-2b-tasks.md` |
| Analyze | `specs/analyze/2026-11-28-phase-2b.md` |

## 1. Summary
Package the MCP server as a container: `Dockerfile`, `.dockerignore`, `docker-compose.yml`,
documentation, and a gate that brings the compose service up and drives it with an MCP client
over HTTP.

## 2. Deliverables
| # | Deliverable | REQs |
| --- | --- | --- |
| D2b.1 | Traceability tool accepts phase labels (`2b`) | Art. 2 (tooling) |
| D2b.2 | `Dockerfile` + `.dockerignore` | CTR-001, CTR-004 |
| D2b.3 | `docker-compose.yml` with healthcheck | CTR-002, CTR-005 |
| D2b.4 | Gate: build, `compose up`, MCP over HTTP validate + draft render, file owned by host user; stdio via `docker run -i` | CTR-003, CTR-004, CTR-005 |
| D2b.5 | README section and CI job building the image | — |

## 3. Phase gate (executable)
```
uv run pytest -m docker tests/e2e/test_phase2b_gate.py -q
```
Builds the image with the host `UID`/`GID`, starts the compose project with a temporary
`FRAMEDOWN_WORKDIR`, waits for `healthy`, connects a FastMCP client to
`http://127.0.0.1:<port>/mcp`, runs `init`, `validate`, `render` (draft) and `render_status`,
checks the MP4 with ffprobe and its owner, then `compose down`. A second test runs
`docker run -i` over stdio.

## 4. Risks
| Risk | Mitigation |
| --- | --- |
| Image build needs the network (apt, PyPI, Playwright CDN) | Only in the `docker` marker tests and a dedicated CI job; never in fast tests |
| Port clash on 8000 in CI/dev | `FRAMEDOWN_PORT` variable in the compose file; the gate picks a free port |
| Files written as root on the host | Non-root user with `UID`/`GID` build args |

## Constitution check
Art. 7: non-root user, port bound to 127.0.0.1 by the compose file, root confinement unchanged.
Art. 3: base image and packages are Debian/PSF/Apache-licensed; Chromium is downloaded by
Playwright at build time (not redistributed in the wheel).
