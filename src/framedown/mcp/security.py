"""HTTP hardening for the MCP server: loopback Host and Origin only (DNS rebinding, browser CSRF).

The MCP transport specification asks local servers to validate ``Origin``; ``Host`` is checked
too so a rebinding page cannot reach ``127.0.0.1`` under a foreign name.
"""

import ipaddress
from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any
from urllib.parse import urlsplit

from starlette.middleware import Middleware

LOOPBACK = {"127.0.0.1", "localhost", "::1"}
Scope = MutableMapping[str, Any]
ASGIApp = Callable[[Scope, Callable[[], Awaitable[Any]], Callable[[Any], Awaitable[None]]], Awaitable[None]]


def extra_hosts(bind: str) -> list[str]:
    """Names to accept besides loopback for a server bound to ``bind`` (none for loopback/wildcard)."""
    try:
        if ipaddress.ip_address(bind).is_unspecified:
            return []
    except ValueError:
        pass
    return [] if bind in LOOPBACK else [bind]


def _hostname(value: str) -> str:
    return (urlsplit(f"//{value}").hostname or "").lower()


class LocalOnly:
    def __init__(self, app: ASGIApp, hosts: list[str] | None = None) -> None:
        self.app = app
        self.allowed = LOOPBACK | {h.lower() for h in hosts or []}

    async def __call__(
        self, scope: Scope, receive: Callable[[], Awaitable[Any]], send: Callable[[Any], Awaitable[None]]
    ) -> None:
        if scope["type"] == "http":
            headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
            host_ok = _hostname(headers.get("host", "")) in self.allowed
            origin = headers.get("origin")
            origin_ok = origin is None or (urlsplit(origin).hostname or "").lower() in self.allowed
            if not (host_ok and origin_ok):
                body = b"forbidden: framedown only answers loopback Host and Origin headers"
                await send(
                    {
                        "type": "http.response.start",
                        "status": 403,
                        "headers": [(b"content-type", b"text/plain")],
                    }
                )
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)


def local_only(hosts: list[str] | None = None) -> list[Middleware]:
    """Middleware list for ``http_app`` / ``run(transport="http")``; ``hosts`` adds names."""
    return [Middleware(LocalOnly, hosts=hosts)]
