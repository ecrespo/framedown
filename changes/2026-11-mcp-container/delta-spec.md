# Delta spec — MCP server container (Phase 2b)

## PRD §5.1 roadmap — ADDED row (after Phase 2)
| 2b · Container | 0.2.x | `Dockerfile` and `docker-compose.yml` for the MCP server (streamable HTTP, project volume, non-root, healthcheck) |

## PRD requirements — ADDED

| ID | Priority | Phase | Requirement (EARS) |
| --- | --- | --- | --- |
| REQ-CTR-001 | MUST | 2b | THE SYSTEM SHALL ship a `Dockerfile` whose image contains `framedown[mcp]`, the Chromium headless shell and ffmpeg, runs as a non-root user, and by default starts `framedown mcp --http --host 0.0.0.0 --port 8000 --root /work`. |
| REQ-CTR-002 | MUST | 2b | THE SYSTEM SHALL ship a `docker-compose.yml` with a service `framedown-mcp` that builds that image, publishes port 8000 on `127.0.0.1` only, mounts a host project directory at `/work`, and declares a healthcheck. |
| REQ-CTR-003 | MUST | 2b | WHEN the compose service is up, THE SYSTEM SHALL let an MCP client connected to `http://127.0.0.1:8000/mcp` validate and render a video in the mounted directory, writing the output file into that directory with the host user's ownership preserved through the `UID`/`GID` build arguments (compose variables `FRAMEDOWN_UID`/`FRAMEDOWN_GID`). |
| REQ-CTR-004 | SHOULD | 2b | THE SYSTEM SHALL allow the same image to serve MCP over stdio with `docker run -i --rm -v "$PWD:/work" framedown framedown mcp --root /work`. |
| REQ-CTR-005 | MUST | 2b | IF the container's healthcheck cannot open the MCP port, THEN THE SYSTEM SHALL report the container as unhealthy. |

## Technical design — ADDED §3.8 Container
Multi-stage build on `python:3.14-slim`: the builder stage installs the locked environment
with `uv sync --locked --no-dev --extra mcp --no-editable`; the runtime stage copies the
virtual environment, installs `ffmpeg` and the Chromium headless shell with its system
libraries (`playwright install --with-deps chromium --only-shell`, browsers in
`/opt/ms-playwright`), creates user `framedown` (`UID`/`GID` build args, default 1000), and
sets `WORKDIR /work`. No network is needed at render time; the network guard still applies.

## Tooling — MODIFIED
`tools/traceability.py --phase` and `specs/SHIPPED_PHASE` accept labels `N` or `Nx`
(`2b` sorts after `2` and before `3`).
