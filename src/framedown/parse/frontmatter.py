"""YAML front matter → validated `Video` keyword arguments (API §A.2)."""

import difflib
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import yaml

from framedown.parse.directives import ValueParseError, parse_duration, parse_enter, parse_transition
from framedown.spec.models import Diagnostic

SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}
KNOWN_KEYS = (
    "framedown",
    "title",
    "size",
    "fps",
    "theme",
    "transition",
    "duration",
    "enter",
    "style",
    "voice",
    "tts",
    "music",
    "captions",
    "lang",
    "languages",
    "voices",
    "sync",
    "seed",
)
STYLE_KEYS = ("background", "color", "accent", "font", "code_font", "font_scale")
_WXH = re.compile(r"^\s*(\d+)\s*[x×]\s*(\d+)\s*$")
_CLOSE = re.compile(r"^(---|\.\.\.)[ \t]*$")


class _Loader(yaml.SafeLoader):
    """SafeLoader without YAML 1.1 sexagesimal numbers, so `size: 16:9` stays a string."""


_Loader.yaml_implicit_resolvers = {
    key: [
        (tag, regexp)
        for tag, regexp in resolvers
        if tag not in {"tag:yaml.org,2002:int", "tag:yaml.org,2002:float"}
    ]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
_Loader.add_implicit_resolver(
    "tag:yaml.org,2002:int",
    re.compile(r"^(?:[-+]?(?:0|[1-9][0-9_]*)|0x[0-9a-fA-F_]+|0o?[0-7_]+)$"),
    list("-+0123456789"),
)
_Loader.add_implicit_resolver(
    "tag:yaml.org,2002:float",
    re.compile(
        r"^(?:[-+]?(?:[0-9][0-9_]*)?\.[0-9_]*(?:[eE][-+]?[0-9]+)?|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))$"
    ),
    list("-+0123456789."),
)


def safe_load(text: str) -> object:
    return yaml.load(text, Loader=_Loader)  # noqa: S506  # nosec B506 - _Loader subclasses SafeLoader


def normalize(text: str) -> str:
    return text.removeprefix("﻿").replace("\r\n", "\n").replace("\r", "\n")


def parse_size(value: object) -> tuple[int, int]:
    text = str(value).strip()
    if text in SIZES:
        return SIZES[text]
    match = _WXH.match(text)
    if match:
        width, height = int(match[1]), int(match[2])
        if all(v % 2 == 0 and 16 <= v <= 7680 for v in (width, height)):
            return width, height
        raise ValueParseError("FD-E003", f"invalid size {text!r}: width and height must be even, 16–7680")
    raise ValueParseError("FD-E003", f"invalid size {text!r}; expected 16:9, 9:16, 1:1 or WxH")


@dataclass
class FrontMatter:
    data: dict[str, Any] = field(default_factory=dict)
    body: str = ""
    body_line: int = 1
    diagnostics: list[Diagnostic] = field(default_factory=list)


def _str(value: object) -> str:
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        raise ValueParseError("FD-E013", f"expected a string, got {type(value).__name__}")
    return str(value)


def _int_range(low: int, high: int) -> Callable[[object], int]:
    def check(value: object) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
            raise ValueParseError("FD-E013", f"expected an integer between {low} and {high}, got {value!r}")
        return value

    return check


def _choice(*options: str) -> Callable[[object], str]:
    def check(value: object) -> str:
        if value is True:
            value = "on"
        elif value is False:
            value = "off"
        if value not in options:
            raise ValueParseError("FD-E013", f"expected one of {', '.join(options)}, got {value!r}")
        return str(value)

    return check


def _string_list(value: object) -> list[str]:
    if isinstance(value, str):
        return [v.strip() for v in value.split(",") if v.strip()]
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return list(value)
    raise ValueParseError("FD-E013", "expected a list of language codes")


def _string_map(value: object) -> dict[str, str]:
    if isinstance(value, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
        return dict(value)
    raise ValueParseError("FD-E013", "expected a mapping of strings")


def _style(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueParseError("FD-E013", "style must be a mapping")
    unknown = sorted(set(value) - set(STYLE_KEYS))
    if unknown:
        raise ValueParseError("FD-E013", f"unknown style keys: {', '.join(map(str, unknown))}")
    out: dict[str, Any] = {}
    for key, raw in value.items():
        if key == "font_scale":
            if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not 0.5 <= raw <= 2:
                raise ValueParseError("FD-E013", "style.font_scale must be a number between 0.5 and 2")
            out[key] = float(raw)
        else:
            out[key] = _str(raw)
    return out


def _music(value: object) -> dict[str, Any] | None:
    if value is None:
        return None
    if isinstance(value, str):
        return {"src": value}
    if isinstance(value, dict) and isinstance(value.get("src"), str):
        return dict(value)
    raise ValueParseError("FD-E013", "music must be a path or a mapping with 'src'")


def _version(value: object) -> int:
    if value != 1 or isinstance(value, bool):
        raise ValueParseError(
            "FD-E002", f"unsupported framedown format version {value!r}; this release reads 1"
        )
    return 1


def _seed(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueParseError("FD-E013", "seed must be an integer")
    return value


Converter = Callable[[object], Any]
CONVERTERS: dict[str, tuple[str, Converter]] = {
    "framedown": ("version", _version),
    "title": ("title", _str),
    "fps": ("fps", _int_range(1, 120)),
    "theme": ("theme", _str),
    "transition": ("transition", lambda v: parse_transition(_str(v))),
    "duration": ("duration", lambda v: parse_duration(v if isinstance(v, (int, float)) else _str(v))),
    "enter": ("enter", lambda v: parse_enter(_str(v))),
    "style": ("style", _style),
    "voice": ("voice", lambda v: None if v is None else _str(v)),
    "tts": ("tts", _str),
    "music": ("music", _music),
    "captions": ("captions", _choice("off", "on", "burn")),
    "lang": ("lang", _str),
    "languages": ("languages", _string_list),
    "voices": ("voices", _string_map),
    "sync": ("sync", _choice("independent", "longest")),
    "seed": ("seed", _seed),
}


def _key_lines(yaml_text: str, first_line: int) -> dict[str, int]:
    lines: dict[str, int] = {}
    for offset, line in enumerate(yaml_text.split("\n")):
        match = re.match(r"^([A-Za-z_][\w-]*)\s*:", line)
        if match and match[1] not in lines:
            lines[match[1]] = first_line + offset
    return lines


def parse_front_matter(text: str, *, file: str | None) -> FrontMatter:
    text = normalize(text)
    lines = text.split("\n")
    if not lines or lines[0].rstrip() != "---":
        return FrontMatter(body=text, body_line=1)
    end = next((i for i in range(1, len(lines)) if _CLOSE.match(lines[i])), None)
    if end is None:
        return FrontMatter(body=text, body_line=1)
    result = FrontMatter(body="\n".join(lines[end + 1 :]), body_line=end + 2)
    yaml_text = "\n".join(lines[1:end])

    def diag(code: str, message: str, line: int) -> None:
        severity = "error" if code.startswith("FD-E") else "warning"
        result.diagnostics.append(
            Diagnostic(code=code, severity=severity, message=message, file=file, line=line)
        )

    try:
        raw = safe_load(yaml_text)
    except yaml.YAMLError as err:
        mark = getattr(err, "problem_mark", None)
        line = 2 + mark.line if mark is not None else 1
        diag("FD-E001", f"front matter is not valid YAML: {getattr(err, 'problem', err)}", line)
        return result
    if raw is None:
        return result
    if not isinstance(raw, dict):
        diag("FD-E001", "front matter must be a YAML mapping", 1)
        return result
    key_lines = _key_lines(yaml_text, first_line=2)
    for key, value in raw.items():
        line = key_lines.get(str(key), 1)
        if key == "size":
            try:
                result.data["width"], result.data["height"] = parse_size(value)
            except ValueParseError as err:
                diag(err.code, str(err), line)
            continue
        if key not in CONVERTERS:
            close = difflib.get_close_matches(str(key), KNOWN_KEYS, n=1, cutoff=0.6)
            hint = f"; did you mean {close[0]!r}?" if close else ""
            diag("FD-W100", f"unknown front-matter key {key!r}{hint}", line)
            continue
        name, convert = CONVERTERS[key]
        try:
            result.data[name] = convert(value)
        except ValueParseError as err:
            diag(err.code, f"{key}: {err}", line)
    return result
