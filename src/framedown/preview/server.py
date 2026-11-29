"""Serve the compiled player and push `reload` over SSE when sources change (REQ-PRV-001).

Only two routes exist: ``/`` (the player of the current file) and ``/events``; media are
embedded as data URLs, so no file is ever served from disk.
"""

import asyncio
import contextlib
from collections.abc import AsyncIterator, Callable
from html import escape
from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import HTMLResponse, Response, StreamingResponse
from starlette.routing import Route
from watchfiles import awatch

from framedown import api
from framedown.export.html import player_html
from framedown.spec.errors import FormatError, FramedownError

KEEPALIVE = 15.0
CLIENT = """<script>
(function () {
  var source = new EventSource("/events");
  source.addEventListener("reload", function () { location.reload(); });
})();
</script>"""


def page_for(path: Path, lang: str | None = None) -> str:
    """The player page of ``path``, or an error page listing the diagnostics."""
    try:
        html = api.preview_page(path, lang=lang)
    except FormatError as err:
        items = "".join(
            f"<li><code>{escape(d.code)}</code> {escape(d.message)} (line {d.line})</li>"
            for d in err.diagnostics
        )
        return f"<!doctype html><meta charset='utf-8'><title>framedown: errors</title><h1>{escape(path.name)}</h1><ul>{items}</ul>{CLIENT}"
    except FramedownError as err:
        return f"<!doctype html><meta charset='utf-8'><title>framedown: error</title><pre>{escape(err.text)}</pre>{CLIENT}"
    return player_html(html).replace("</body>", f"{CLIENT}\n</body>", 1)


def _watched(source: Path) -> Callable[[object, str], bool]:
    base = source.parent.resolve()
    names = {source.resolve(), base / "framedown.toml"}
    folders = (base / "i18n", base / "assets")

    def accept(_change: object, raw: str) -> bool:
        path = Path(raw).resolve()
        return path in names or any(path.is_relative_to(folder) for folder in folders)

    return accept


class _Hub:
    def __init__(self) -> None:
        self.clients: set[asyncio.Queue[str]] = set()

    def publish(self, event: str) -> None:
        for queue in list(self.clients):
            queue.put_nowait(event)


LOCAL_HOSTS = ["127.0.0.1", "localhost", "[::1]", "::1"]


def create_app(source: Path, *, lang: str | None = None, hosts: list[str] | None = None) -> Starlette:
    """``hosts``: accepted ``Host`` header names (default: loopback only, against DNS rebinding)."""
    source = source.resolve()
    hub = _Hub()

    async def index(_request: Request) -> Response:
        html = await asyncio.to_thread(page_for, source, lang)
        return HTMLResponse(html, headers={"Cache-Control": "no-store"})

    async def events(request: Request) -> Response:
        queue: asyncio.Queue[str] = asyncio.Queue()
        hub.clients.add(queue)

        async def stream() -> AsyncIterator[str]:
            try:
                yield ": connected\n\n"
                while not await request.is_disconnected():
                    try:
                        event = await asyncio.wait_for(queue.get(), timeout=KEEPALIVE)
                    except TimeoutError:
                        yield ": keepalive\n\n"
                        continue
                    yield f"event: {event}\ndata: 1\n\n"
            finally:
                hub.clients.discard(queue)

        return StreamingResponse(
            stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
        )

    @contextlib.asynccontextmanager
    async def lifespan(_app: Starlette) -> AsyncIterator[None]:
        stop = asyncio.Event()

        async def watch() -> None:
            async for _changes in awatch(
                source.parent, watch_filter=_watched(source), stop_event=stop, debounce=50, step=25
            ):
                hub.publish("reload")

        task = asyncio.create_task(watch())
        try:
            yield
        finally:
            stop.set()
            hub.publish("bye")
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    return Starlette(
        routes=[Route("/", index), Route("/events", events)],
        middleware=[Middleware(TrustedHostMiddleware, allowed_hosts=[*LOCAL_HOSTS, *(hosts or [])])],
        lifespan=lifespan,
    )


def serve(source: Path, *, host: str = "127.0.0.1", port: int = 8765, lang: str | None = None) -> None:
    import uvicorn  # noqa: PLC0415

    extra = [] if host in LOCAL_HOSTS else [host]
    uvicorn.run(create_app(source, lang=lang, hosts=extra), host=host, port=port, log_level="warning")
