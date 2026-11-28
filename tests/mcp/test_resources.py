"""T-210 — MCP resources and prompts (REQ-MCP-004)."""

from pathlib import Path
from typing import Any

import pytest
from fastmcp import Client
from tests.mcp.conftest import run

import framedown
from framedown.mcp import create_server

EXAMPLES = ["reference_demo", "explainer", "narrated", "multilingual"]


def _with_client(project: Path, fn: Any) -> Any:
    async def go() -> Any:
        async with Client(create_server(project)) as client:
            return await fn(client)

    return run(go())


def _read(project: Path, uri: str) -> str:
    async def fn(client: Client) -> str:
        contents = await client.read_resource(uri)
        return "".join(getattr(c, "text", "") for c in contents)

    return str(_with_client(project, fn))


@pytest.mark.req("REQ-MCP-004")
def test_resources_listed(project: Path) -> None:
    async def fn(client: Client) -> tuple[set[str], set[str]]:
        resources = {str(r.uri) for r in await client.list_resources()}
        templates = {t.uri_template for t in await client.list_resource_templates()}
        return resources, templates

    resources, templates = _with_client(project, fn)
    assert "framedown://spec" in resources
    assert {
        "framedown://layouts/{name}",
        "framedown://themes/{name}",
        "framedown://examples/{name}",
    } <= templates


@pytest.mark.req("REQ-MCP-004")
def test_spec_layout_theme_resources(project: Path) -> None:
    spec = _read(project, "framedown://spec")
    assert "## Front matter" in spec
    assert '"properties"' in spec
    bars = _read(project, "framedown://layouts/bars")
    assert bars.startswith("# Layout: bars")
    example = bars.split("```markdown\n", 1)[1].split("```", 1)[0]
    assert framedown.validate("bars.md", text=example) == []
    theme = _read(project, "framedown://themes/midnight")
    assert "--fd-" in theme
    assert "Inter" in theme


@pytest.mark.req("REQ-MCP-004")
@pytest.mark.parametrize("name", EXAMPLES)
def test_examples_validate(project: Path, name: str) -> None:
    text = _read(project, f"framedown://examples/{name}")
    assert text.startswith("---\n")
    errors = [d for d in framedown.validate(f"{name}.md", text=text) if d.severity == "error"]
    assert errors == []


def test_unknown_resource_name(project: Path) -> None:
    async def fn(client: Client) -> Exception | None:
        try:
            await client.read_resource("framedown://layouts/hexagon")
        except Exception as exc:
            return exc
        return None

    error = _with_client(project, fn)
    assert error is not None
    assert "FD-E011" in str(error)


@pytest.mark.req("REQ-MCP-004")
def test_prompts(project: Path) -> None:
    (project / "notes.md").write_text("# Caching\nMemory is fast.\n", encoding="utf-8")

    async def fn(client: Client) -> tuple[set[str], str, str, str]:
        names = {p.name for p in await client.list_prompts()}
        topic = await client.get_prompt(
            "video_from_topic", {"topic": "CDNs", "duration_s": "45", "lang": "es"}
        )
        doc = await client.get_prompt("video_from_document", {"path": "notes.md"})
        marp = await client.get_prompt("video_from_marp", {"path": "deck.md"})
        text = lambda r: "\n".join(m.content.text for m in r.messages)  # noqa: E731
        return names, text(topic), text(doc), text(marp)

    names, topic, doc, marp = _with_client(project, fn)
    assert names == {"video_from_topic", "video_from_document", "video_from_marp"}
    assert "CDNs" in topic
    assert "45" in topic
    assert "es" in topic
    for word in ("validate", "plan", "check", "snapshot", "render"):
        assert word in topic
    assert "Memory is fast." in doc
    assert "deck.md" in marp


def test_document_prompt_is_confined(project: Path) -> None:
    async def fn(client: Client) -> Exception | None:
        try:
            await client.get_prompt("video_from_document", {"path": "../secret.md"})
        except Exception as exc:
            return exc
        return None

    error = _with_client(project, fn)
    assert error is not None
    assert "FD-E500" in str(error)
