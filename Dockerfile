# syntax=docker/dockerfile:1
# framedown image: MCP server and CLI (Phase 2b REQ-CTR-001; Phase 5 REQ-PKG-005: base pinned by digest,
# Chromium pinned by the locked Playwright version).
#   docker compose up -d                      # streamable HTTP on 127.0.0.1:8000/mcp
#   docker run -i --rm -v "$PWD:/work" framedown framedown mcp --root /work   # stdio

FROM python:3.14-slim-trixie@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604 AS builder
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /src
COPY pyproject.toml uv.lock README.md LICENSE NOTICE ./
RUN uv sync --locked --no-dev --extra mcp --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev --extra mcp --no-editable

FROM python:3.14-slim-trixie@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604
ARG UID=1000
ARG GID=1000
ENV PATH=/opt/venv/bin:$PATH \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
COPY --from=builder /opt/venv /opt/venv
RUN playwright install --with-deps chromium --only-shell \
    && rm -rf /var/lib/apt/lists/* /root/.cache
RUN groupadd --non-unique --gid "${GID}" framedown \
    && useradd --non-unique --uid "${UID}" --gid "${GID}" --create-home --shell /usr/sbin/nologin framedown \
    && mkdir -p /work \
    && chown framedown:framedown /work
COPY --from=builder /src/LICENSE /src/NOTICE /usr/share/doc/framedown/
USER framedown
WORKDIR /work
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import socket; socket.create_connection(('127.0.0.1', 8000), 2).close()"]
CMD ["framedown", "mcp", "--http", "--host", "0.0.0.0", "--port", "8000", "--root", "/work"]
