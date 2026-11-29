# Proposal — Phase 2b: MCP server container

**Status:** Approved 2026-11-28 by the owner ("Agrega como fase implementar Dockerfile y
docker-compose para el servidor mcp") · folded into the PRD and technical design.

## Why
Agents and teams want to run the framedown MCP server without installing Python 3.14,
Chromium and ffmpeg on the host. A container image plus a compose file gives a one-command,
reproducible server reachable over streamable HTTP, with the project folder mounted as the root.

## What
- A new roadmap phase **2b · Container** (version 0.2.x), between Phase 2 and Phase 3, so the
  numbering of Phases 3–6 (and the versions 0.3–1.0 cited across the specs) stays unchanged.
- `Dockerfile` (multi-stage, non-root, Chromium headless shell, ffmpeg, `framedown[mcp]`),
  `.dockerignore`, `docker-compose.yml` (service `framedown-mcp`, port published on
  127.0.0.1 only, project volume, healthcheck).
- Phase 5's REQ-PKG-005 (pinned render image used for determinism) stays in Phase 5 and will
  build on this Dockerfile.
- `tools/traceability.py` and `specs/SHIPPED_PHASE` accept phase labels such as `2b`.

## Risks
The HTTP transport has no authentication: the compose file publishes the port on 127.0.0.1
only, and the README says so. Image size (~1 GB with Chromium) is acceptable for a server image.
