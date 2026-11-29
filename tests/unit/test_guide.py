"""T-701 — the user guide cites real commands and its video snippets validate (REQ-DOC-001, REQ-DOC-002)."""

import re
import shlex
from pathlib import Path
from typing import Any

import pytest
import typer.main

import framedown
from framedown import cli

ROOT = Path(__file__).parents[2]
GUIDE = ROOT / "docs" / "guide.md"
SECTIONS = ("install", "write", "check", "render", "narration", "caption", "language", "marp", "example")
_FENCE = re.compile(r"^```(\w*)[^\n]*\n(.*?)^```", re.S | re.M)
_INLINE = re.compile(r"`(framedown [^`]+)`")


def _guide() -> str:
    return GUIDE.read_text(encoding="utf-8")


def command_lines(text: str) -> list[str]:
    """Every `framedown …` invocation in shell blocks and inline code."""
    lines: list[str] = []
    for lang, body in _FENCE.findall(text):
        if lang in {"bash", "console", "sh", "shell"}:
            for raw in body.splitlines():
                line = raw.strip().removeprefix("$ ")
                if line.startswith("framedown "):
                    lines.append(line.split(" #")[0])
    without_fences = _FENCE.sub("", text)
    lines += _INLINE.findall(without_fences)
    return lines


def _options(command: Any) -> set[str]:
    names: set[str] = set()
    for param in command.params:
        names.update(param.opts)
        names.update(param.secondary_opts)
    return names | {"--help"}


def resolve(line: str) -> tuple[Any, list[str]]:
    """Return the command a line runs and the options it passes; fails on unknown commands."""
    root = typer.main.get_command(cli.app)
    tokens = shlex.split(line)[1:]
    command: Any = root
    while hasattr(command, "commands") and tokens and not tokens[0].startswith("-"):
        name = tokens.pop(0)
        sub = command.commands.get(name)
        assert sub is not None, f"unknown command {name!r} in `{line}`"
        command = sub
    options = [t.split("=")[0] for t in tokens if re.fullmatch(r"--?[a-z][\w-]*(=.*)?", t)]
    return command, options


@pytest.mark.req("REQ-DOC-001")
def test_guide_has_every_section() -> None:
    headings = [h.lower() for h in re.findall(r"^##+ (.+)$", _guide(), re.M)]
    for topic in SECTIONS:
        assert any(topic in h for h in headings), f"no section about {topic!r}"


@pytest.mark.req("REQ-DOC-001")
def test_guide_cites_only_real_commands_and_options() -> None:
    lines = command_lines(_guide())
    assert len(lines) >= 15, "the guide should show the commands it explains"
    seen: set[str] = set()
    for line in lines:
        command, options = resolve(line)
        seen.add(command.name or "")
        allowed = _options(command)
        for option in options:
            assert option in allowed, f"`{line}`: {option} is not an option of {command.name}"
    for name in (
        "install",
        "doctor",
        "init",
        "validate",
        "plan",
        "check",
        "snapshot",
        "render",
        "translate",
        "marp",
    ):
        assert name in seen, f"the guide never runs `{name}`"


def test_resolve_rejects_unknown_commands_and_options() -> None:
    with pytest.raises(AssertionError):
        resolve("framedown publish video.md")
    command, options = resolve("framedown render video.md --lang es,en -o out.mp4")
    assert command.name == "render"
    assert options == ["--lang", "-o"]
    assert "--nope" not in _options(command)


def video_snippets(text: str) -> list[str]:
    return [
        body
        for lang, body in _FENCE.findall(text)
        if lang == "markdown" and body.startswith("---\n") and "framedown:" in body.split("\n---", 1)[0]
    ]


@pytest.mark.req("REQ-DOC-002")
def test_guide_video_snippets_validate(tmp_path: Path) -> None:
    snippets = video_snippets(_guide())
    assert len(snippets) >= 2, "the guide needs complete video examples"
    for index, snippet in enumerate(snippets):
        errors = [
            d for d in framedown.validate(tmp_path / f"s{index}.md", text=snippet) if d.severity == "error"
        ]
        assert not errors, f"snippet {index}: {[str(d) for d in errors]}"
