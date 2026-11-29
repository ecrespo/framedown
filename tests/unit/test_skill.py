"""T-207 — the agent skill shipped with the package (REQ-SKL-001, REQ-SKL-002, REQ-SKL-004)."""

import re
from importlib.resources import files
from pathlib import Path

import pytest
import yaml

import framedown
from framedown.cli import app

SKILL = Path(str(files("framedown.skills") / "framedown"))
SPANS = re.compile(r"`([^`\n]+)`")


def _texts() -> dict[str, str]:
    return {str(p.relative_to(SKILL)): p.read_text(encoding="utf-8") for p in SKILL.rglob("*.md")}


def _cli_commands() -> set[str]:
    names = {c.name or (c.callback.__name__ if c.callback else "") for c in app.registered_commands}
    groups = {g.name or "" for g in app.registered_groups}
    return {n.rstrip("_") for n in names | groups}


@pytest.mark.req("REQ-SKL-001")
def test_skill_layout_and_frontmatter() -> None:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    _, front, _ = text.split("---", 2)
    meta = yaml.safe_load(front)
    assert meta["name"] == "framedown"
    assert 0 < len(meta["description"]) <= 1024
    for name in ("format", "layouts", "motion", "voice", "review"):
        assert (SKILL / "references" / f"{name}.md").is_file()
    assert len(list((SKILL / "references" / "recipes").glob("*.md"))) >= 3


@pytest.mark.req("REQ-SKL-002")
def test_cited_cli_commands_exist() -> None:
    commands = _cli_commands()
    cited = {
        (path, span.split()[1])
        for path, text in _texts().items()
        for span in SPANS.findall(text)
        if span.startswith("framedown ") and len(span.split()) > 1
    }
    assert cited
    missing = {(path, cmd) for path, cmd in cited if cmd not in commands}
    assert not missing


@pytest.mark.req("REQ-SKL-002")
def test_cited_mcp_tools_exist() -> None:
    from framedown.mcp import TOOLS

    cited = {
        (path, match)
        for path, text in _texts().items()
        for span in SPANS.findall(text)
        for match in re.findall(r"\b([a-z_]+)\(", span)
    }
    assert {name for _, name in cited} >= {"validate", "plan", "check", "snapshot", "render", "render_status"}
    assert not {(p, n) for p, n in cited if n not in TOOLS}


@pytest.mark.req("REQ-SKL-002")
def test_recipe_examples_validate() -> None:
    blocks = [
        (path, block)
        for path, text in _texts().items()
        for block in re.findall(r"```markdown\n(.*?)```", text, re.S)
    ]
    assert len(blocks) >= 4
    for path, block in blocks:
        errors = [d for d in framedown.validate(f"{path}.md", text=block) if d.severity == "error"]
        assert errors == [], (path, errors)


@pytest.mark.req("REQ-SKL-004")
def test_skill_prescribes_loop_and_limits() -> None:
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    loop = text[text.index("## The loop") : text.index("## Limits")]
    positions = [
        loop.index(word)
        for word in (
            "**validate**",
            "**plan**",
            "**check**",
            "**snapshot**",
            "**draft render**",
            "**final render**",
        )
    ]
    assert positions == sorted(positions)
    assert "transition" in loop
    assert "12 on-screen words" in text
    assert "2.5 words per second" in text
