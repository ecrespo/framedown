"""Scene directive comments and the transition / enter grammars (API §A.3, §A.4)."""

import re
from dataclasses import dataclass, field
from typing import Any

from framedown.spec.models import (
    DEFAULT_TRANSITION_SECONDS,
    ENTERS,
    TRANSITIONS,
    Diagnostic,
    Transition,
)

KNOWN_DIRECTIVES = (
    "layout",
    "duration",
    "transition",
    "enter",
    "id",
    "class",
    "bg",
    "color",
    "accent",
    "font",
)
STYLE_DIRECTIVES = {"bg": "background", "color": "color", "accent": "accent", "font": "font"}
_ID = re.compile(r"^[a-z][a-z0-9-]*$")
_KEY = re.compile(r"^\s*([A-Za-z_][\w-]*)\s*:(.*)$", re.DOTALL)


class ValueParseError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


def parse_transition(text: str) -> Transition:
    parts = text.split()
    if not parts or parts[0] not in TRANSITIONS or len(parts) > 2:
        raise ValueParseError(
            "FD-E004",
            f"invalid transition {text.strip()!r}; expected one of {', '.join(TRANSITIONS)} [seconds]",
        )
    name = parts[0]
    seconds = DEFAULT_TRANSITION_SECONDS
    if len(parts) == 2:
        try:
            seconds = float(parts[1])
        except ValueError:
            raise ValueParseError("FD-E004", f"invalid transition seconds {parts[1]!r}") from None
        if seconds <= 0 and name != "cut":
            raise ValueParseError("FD-E004", f"transition seconds must be > 0, got {parts[1]}")
    if name == "cut":
        seconds = 0.0
    return Transition.model_validate({"name": name, "duration": seconds})


def parse_enter(text: str) -> str:
    value = text.strip()
    if value not in ENTERS:
        raise ValueParseError(
            "FD-E005", f"invalid enter effect {value!r}; expected one of {', '.join(ENTERS)}"
        )
    return value


def parse_duration(text: str | float | int) -> float | str:
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        value = float(text)
    else:
        raw = str(text).strip()
        if raw == "auto":
            return "auto"
        try:
            value = float(raw.removesuffix("s"))
        except ValueError:
            raise ValueParseError(
                "FD-E013", f"invalid duration {raw!r}; expected seconds or 'auto'"
            ) from None
    if value <= 0:
        raise ValueParseError("FD-E013", f"duration must be > 0, got {text}")
    return value


def split_pairs(content: str) -> list[str]:
    """Split on commas that are outside parentheses and quotes."""
    parts: list[str] = []
    depth = 0
    quote = ""
    current: list[str] = []
    for char in content:
        if quote:
            if char == quote:
                quote = ""
        elif char in "\"'":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        elif char == "," and depth == 0:
            parts.append("".join(current))
            current = []
            continue
        current.append(char)
    parts.append("".join(current))
    return [p for p in (part.strip() for part in parts) if p]


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


@dataclass
class DirectiveResult:
    values: dict[str, Any] = field(default_factory=dict)
    style: dict[str, str] = field(default_factory=dict)
    extra: dict[str, str] = field(default_factory=dict)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    consumed: int = 0


def _comment_text(lines: list[str]) -> tuple[str, int] | None:
    if not lines or not lines[0].lstrip().startswith("<!--"):
        return None
    collected: list[str] = []
    for index, line in enumerate(lines):
        collected.append(line)
        if "-->" in line:
            text = "\n".join(collected)
            inner = text.split("<!--", 1)[1].rsplit("-->", 1)[0]
            return inner, index + 1
    return None


def parse_directives(lines: list[str], *, first_line: int, file: str | None) -> DirectiveResult | None:
    """Parse a directive comment starting at ``lines[0]``; None if it is not one."""
    found = _comment_text(lines)
    if found is None:
        return None
    inner, consumed = found
    pairs = split_pairs(inner.replace("\n", " "))
    if not any(_KEY.match(pair) for pair in pairs):
        return None
    result = DirectiveResult(consumed=consumed)

    def diag(code: str, message: str) -> None:
        severity = "error" if code.startswith("FD-E") else "warning"
        result.diagnostics.append(
            Diagnostic(code=code, severity=severity, message=message, file=file, line=first_line)
        )

    for pair in pairs:
        match = _KEY.match(pair)
        if not match:
            diag("FD-E014", f"malformed directive {pair!r}; expected 'key: value'")
            continue
        key, value = match[1], _unquote(match[2])
        try:
            if key.startswith("_"):
                diag("FD-W106", f"Marp directive {key!r} ignored; use `framedown import marp`")
            elif key == "transition":
                result.values[key] = parse_transition(value)
            elif key == "enter":
                result.values[key] = parse_enter(value)
            elif key == "duration":
                result.values[key] = parse_duration(value)
            elif key == "id":
                if not _ID.match(value):
                    raise ValueParseError("FD-E013", f"invalid scene id {value!r}; expected [a-z][a-z0-9-]*")
                result.values[key] = value
            elif key == "class":
                result.values["classes"] = value.split()
            elif key == "layout":
                result.values[key] = value
            elif key in STYLE_DIRECTIVES:
                result.style[STYLE_DIRECTIVES[key]] = value
            else:
                result.extra[key] = value
                diag("FD-W101", f"unknown directive {key!r}")
        except ValueParseError as err:
            diag(err.code, str(err))
    return result
