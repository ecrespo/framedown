"""T-208 — MCP tools, root confinement and `lang` (REQ-MCP-001, REQ-MCP-005, REQ-MCP-008)."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastmcp import Client
from tests.mcp.conftest import run

from framedown.mcp import TOOLS, create_server

EXPECTED = {
    "validate",
    "plan",
    "check",
    "snapshot",
    "render",
    "render_status",
    "cancel_render",
    "translate",
    "list_layouts",
    "list_themes",
    "list_voices",
    "tts_preview",
    "export",
    "init",
}


def _text(result: Any) -> str:
    return "\n".join(getattr(block, "text", "") for block in result.content)


@pytest.mark.req("REQ-MCP-001")
def test_all_tools_with_schemas(project: Path) -> None:
    async def go() -> list[Any]:
        async with Client(create_server(project)) as client:
            return await client.list_tools()

    tools = run(go())
    assert {t.name for t in tools} == EXPECTED == set(TOOLS)
    by_name = {t.name: t for t in tools}
    assert set(by_name["snapshot"].input_schema["required"]) == {"path", "at"}
    assert "lang" in by_name["plan"].input_schema["properties"]
    assert all(t.description for t in tools)


@pytest.mark.req("REQ-MCP-001")
def test_validate_plan_check(call: Callable[..., Any]) -> None:
    valid = call("validate", {"path": "video.md"}).structured_content
    assert valid == {"valid": True, "diagnostics": [], "scenes": 2, "duration": 2.0}
    bad = call("validate", {"source": "<!-- transition: spin -->\n# A\n"}).structured_content
    assert bad["valid"] is False
    assert bad["diagnostics"][0]["code"] == "FD-E004"
    plan = call("plan", {"path": "video.md"}).structured_content
    assert (plan["frames"], plan["scenes"][1]["transition"]["name"]) == (20, "fade")
    check = call(
        "check", {"source": "# A\n" + " ".join(["w"] * 20) + "\n", "strict": True}
    ).structured_content
    assert check["ok"] is False
    assert check["findings"][0]["code"] == "FD-W102"


def test_validate_needs_path_or_source(call: Callable[..., Any]) -> None:
    result = call("validate", {})
    assert result.is_error
    assert _text(result).startswith("FD-E013")


@pytest.mark.req("REQ-MCP-001")
def test_snapshot_returns_image_blocks(call: Callable[..., Any], project: Path) -> None:
    result = call("snapshot", {"path": "video.md", "at": ["s2.mid", 0.5]})
    images = result.structured_content["images"]
    assert [i["at"] for i in images] == [1.5, 0.5]
    assert all((project / i["path"]).is_file() for i in images)
    assert all(i["path"].startswith(".framedown/snapshots/") for i in images)
    assert [b.type for b in result.content].count("image") == 2


@pytest.mark.req("REQ-MCP-001")
def test_lists_export_init(call: Callable[..., Any], project: Path) -> None:
    assert "bars" in [entry["name"] for entry in call("list_layouts").structured_content["layouts"]]
    assert call("list_themes").structured_content["themes"][0]["name"] == "midnight"
    assert [v["engine"] for v in call("list_voices", {"lang": "es"}).structured_content["voices"]] == ["tone"]
    out = call("export", {"path": "video.md", "format": "hyperframes", "output": "hf"}).structured_content
    assert out == {"path": "hf/index.html"}
    assert (project / "hf" / "index.html").is_file()
    files = call("init", {"dir": "new"}).structured_content["files"]
    assert sorted(files) == ["new/framedown.toml", "new/video.md"]


def test_engine_tools_report_missing_dependency(call: Callable[..., Any]) -> None:
    for name, args in [("translate", {"path": "video.md", "to": ["en"]}), ("tts_preview", {"text": "hola"})]:
        result = call(name, args)
        assert result.is_error
        assert _text(result).startswith("FD-E600")


@pytest.mark.req("REQ-MCP-005")
@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("validate", {"path": "../outside.md"}),
        ("plan", {"path": "/etc/hosts"}),
        ("snapshot", {"path": "video.md", "at": [0], "out_dir": "../shots"}),
        ("render", {"path": "video.md", "output": "../escape.mp4"}),
        ("export", {"path": "video.md", "format": "html", "output": "/tmp/fd-escape"}),
        ("init", {"dir": "../elsewhere"}),
    ],
)
def test_paths_outside_root_rejected(
    call: Callable[..., Any], project: Path, tool: str, args: dict[str, Any]
) -> None:
    (project.parent / "outside.md").write_text("# A\n", encoding="utf-8")
    result = call(tool, args)
    assert result.is_error
    assert _text(result).startswith("FD-E500")
    assert not (project.parent / "shots").exists()
    assert not (project.parent / "elsewhere").exists()
    assert not Path("/tmp/fd-escape").exists()


@pytest.mark.req("REQ-MCP-008")
def test_lang_argument(call: Callable[..., Any]) -> None:
    assert call("plan", {"path": "video.md", "lang": "en"}).structured_content["lang"] == "en"
    wrong = call("plan", {"path": "video.md", "lang": "fr"})
    assert wrong.is_error
    assert _text(wrong).startswith("FD-E013")
    assert call("snapshot", {"path": "video.md", "at": [0], "lang": "fr"}).is_error
    assert call("render", {"path": "video.md", "lang": "fr"}).is_error


def test_errors_carry_code_and_location(call: Callable[..., Any], project: Path) -> None:
    (project / "bad.md").write_text("# A\n---\n<!-- transition: spin -->\n# B\n", encoding="utf-8")
    result = call("plan", {"path": "bad.md"})
    assert result.is_error
    assert _text(result).startswith("FD-E004:")
    assert "bad.md:3" in _text(result)
    assert json.dumps(result.structured_content or {})  # serialisable or empty
