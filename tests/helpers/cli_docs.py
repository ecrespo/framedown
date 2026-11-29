"""Find `framedown …` invocations in Markdown and resolve them against the real CLI."""

import re
import shlex
from typing import Any

import typer.main

from framedown import cli

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def plain(text: str) -> str:
    """Help text without ANSI styles (typer forces colors when GITHUB_ACTIONS is set)."""
    return _ANSI.sub("", text)


FENCE = re.compile(r"^```(\w*)[^\n]*\n(.*?)^```", re.S | re.M)
_INLINE = re.compile(r"`(framedown [^`]+)`")


def command_lines(text: str) -> list[str]:
    """Every `framedown …` invocation in shell blocks and inline code."""
    lines: list[str] = []
    for lang, body in FENCE.findall(text):
        if lang in {"bash", "console", "sh", "shell"}:
            for raw in body.splitlines():
                line = raw.strip().removeprefix("$ ")
                if line.startswith("framedown "):
                    lines.append(line.split(" #")[0])
    lines += _INLINE.findall(FENCE.sub("", text))
    return lines


def options_of(command: Any) -> set[str]:
    names: set[str] = set()
    for param in command.params:
        names.update(param.opts)
        names.update(param.secondary_opts)
    return names | {"--help"}


def resolve(line: str) -> tuple[Any, list[str]]:
    """Return the command a line runs and the options it passes; fails on unknown commands."""
    command: Any = typer.main.get_command(cli.app)
    tokens = shlex.split(line)[1:]
    while hasattr(command, "commands") and tokens and not tokens[0].startswith("-"):
        name = tokens.pop(0)
        sub = command.commands.get(name)
        assert sub is not None, f"unknown command {name!r} in `{line}`"
        command = sub
    options = [t.split("=")[0] for t in tokens if re.fullmatch(r"--?[a-z][\w-]*(=.*)?", t)]
    return command, options


def assert_real_commands(text: str) -> set[str]:
    """Check every cited command and option exists; return the command names seen."""
    seen: set[str] = set()
    for line in command_lines(text):
        command, options = resolve(line)
        seen.add(command.name or "")
        allowed = options_of(command)
        for option in options:
            assert option in allowed, f"`{line}`: {option} is not an option of {command.name}"
    return seen
