"""MCP tests run the server in memory through fastmcp's Client."""

import asyncio
import shutil
from collections.abc import Awaitable, Callable, Coroutine
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("fastmcp")

FIXTURES = Path(__file__).parents[1] / "fixtures"
SMALL = "---\nsize: 320x180\nfps: 10\n---\n<!-- duration: 1 -->\n# A\n---\n<!-- duration: 1, transition: fade 0.4 -->\n# B\n"


def run[T](coro: Coroutine[Any, Any, T]) -> T:
    return asyncio.run(coro)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    root.mkdir()
    (root / "video.md").write_text(SMALL, encoding="utf-8")
    shutil.copytree(FIXTURES / "assets", root / "assets")
    return root


@pytest.fixture
def call(project: Path) -> Callable[..., Any]:
    """Call one tool on a fresh in-memory server rooted at ``project``."""
    from fastmcp import Client

    from framedown.mcp import create_server

    server = create_server(project)

    def _call(name: str, args: dict[str, Any] | None = None, **kwargs: Any) -> Any:
        async def go() -> Any:
            async with Client(server) as client:
                return await client.call_tool(name, args or {}, raise_on_error=False, **kwargs)

        return run(go())

    return _call


Async = Callable[..., Awaitable[Any]]
