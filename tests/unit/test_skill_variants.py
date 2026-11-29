"""T-707 — skill variants for Claude Code, Claude Desktop and general use (REQ-SKL-005…007)."""

import filecmp
import re
import shutil
import subprocess
import sys
import zipfile
from importlib.resources import files
from pathlib import Path

import pytest
import yaml

import framedown
from tests.helpers.cli_docs import FENCE, assert_real_commands, command_lines

ROOT = Path(__file__).parents[2]
SKILLS = ROOT / "skills"
BUNDLED = Path(str(files("framedown.skills") / "framedown"))
VARIANTS = ("claude-code", "claude-desktop", "general")
ZIP = SKILLS / "claude-desktop" / "framedown.zip"
BUILD = ROOT / "tools" / "build_skills.py"
_SPAN = re.compile(r"`([^`\n]+)`")
LOOP = ("validate", "plan", "check", "snapshot", "draft render", "final render")


def _skill(variant: str) -> str:
    return (SKILLS / variant / "framedown" / "SKILL.md").read_text(encoding="utf-8")


def _tool_calls(text: str) -> set[str]:
    return {m for span in _SPAN.findall(text) for m in re.findall(r"\b([a-z_]+)\(", span)}


def _files(folder: Path) -> list[str]:
    return sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file())


@pytest.mark.req("REQ-SKL-005")
@pytest.mark.parametrize("variant", VARIANTS)
def test_variant_frontmatter_and_shared_references(variant: str) -> None:
    text = _skill(variant)
    _, front, _ = text.split("---", 2)
    meta = yaml.safe_load(front)
    assert meta["name"] == "framedown"
    assert 0 < len(meta["description"]) <= 1024
    refs, bundled = SKILLS / variant / "framedown" / "references", BUNDLED / "references"
    assert _files(refs) == _files(bundled)
    for name in _files(bundled):
        assert filecmp.cmp(refs / name, bundled / name, shallow=False), name


@pytest.mark.req("REQ-SKL-006")
@pytest.mark.parametrize("variant", VARIANTS)
def test_variant_prescribes_the_loop_and_cites_real_names(variant: str) -> None:
    from framedown.mcp import TOOLS

    text = _skill(variant)
    loop = text[text.index("## The loop") : text.index("## Limits")]
    positions = [loop.index(f"**{word}**") for word in LOOP]
    assert positions == sorted(positions)
    assert_real_commands(text)
    assert _tool_calls(text) <= set(TOOLS)
    for block in [body for lang, body in FENCE.findall(text) if lang == "markdown"]:
        assert [d for d in framedown.validate("s.md", text=block) if d.severity == "error"] == []


@pytest.mark.req("REQ-SKL-006")
def test_desktop_variant_uses_mcp_tools_only() -> None:
    text = _skill("claude-desktop")
    assert command_lines(text) == [], "Claude Desktop has no shell"
    assert _tool_calls(text) >= {"validate", "plan", "check", "snapshot", "render", "render_status"}


@pytest.mark.req("REQ-SKL-006")
def test_general_variant_uses_the_cli_only() -> None:
    from framedown.mcp import TOOLS

    text = _skill("general")
    assert not (_tool_calls(text) & set(TOOLS)), "the general skill does not assume an MCP server"
    assert "claude" not in text.lower()
    assert {"validate", "plan", "check", "snapshot", "render"} <= assert_real_commands(text)


@pytest.mark.req("REQ-SKL-006")
def test_claude_code_variant_says_how_to_install_it() -> None:
    text = _skill("claude-code")
    assert "framedown skills install" in text
    assert ".claude/skills" in text
    assert {"validate", "snapshot", "render"} <= assert_real_commands(text)


@pytest.mark.req("REQ-SKL-007")
def test_desktop_zip_matches_the_folder() -> None:
    folder = SKILLS / "claude-desktop" / "framedown"
    with zipfile.ZipFile(ZIP) as archive:
        names = sorted(n for n in archive.namelist() if not n.endswith("/"))
        assert names == [f"framedown/{name}" for name in _files(folder)]
        for name in _files(folder):
            assert archive.read(f"framedown/{name}") == (folder / name).read_bytes(), name


@pytest.mark.req("REQ-SKL-007")
def test_build_check_passes_and_detects_drift(tmp_path: Path) -> None:
    ok = subprocess.run([sys.executable, str(BUILD), "--check"], capture_output=True, text=True, check=False)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    copy = tmp_path / "skills"
    shutil.copytree(SKILLS, copy)
    (copy / "general" / "framedown" / "references" / "format.md").write_text("stale\n", encoding="utf-8")
    stale = subprocess.run(
        [sys.executable, str(BUILD), "--check", "--skills", str(copy)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert stale.returncode == 1
    assert "general/framedown/references/format.md" in stale.stdout + stale.stderr
