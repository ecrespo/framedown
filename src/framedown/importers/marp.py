"""Convert a Marp deck into framedown Markdown (REQ-EXP-003).

- Front matter: Marp-only keys (``marp``, ``paginate``, ``header``, ``footer``, …) are dropped;
  ``title``, ``size``, ``lang`` are kept; ``theme`` only when a framedown theme has that name;
  ``backgroundColor``/``color`` become ``style.background``/``style.color``.
- Directive comments: ``_class``, ``_transition``, ``_backgroundColor``, ``_backgroundImage``,
  ``_color`` become one framedown scene directive; the same keys without ``_`` also carry on to
  the following slides, as in Marp.
- Any other HTML comment is a presenter note and becomes ``> [!SAY]`` narration; a slide with
  notes gets ``duration: auto``.
- Image keywords (``bg``, ``fit``, ``w:300`` …) are removed from the alt text.
Fenced code blocks are copied verbatim.
"""

import re
from typing import Any

import yaml

from framedown.plugins import available
from framedown.spec.models import TRANSITIONS

DROPPED = {"marp", "paginate", "header", "footer", "headingdivider", "math", "style", "class", "transition"}
KEPT = ("title", "size", "lang")
SCENE_KEYS = {
    "class": "class",
    "transition": "transition",
    "backgroundcolor": "bg",
    "backgroundimage": "bg",
    "color": "color",
}
MARP_KEYS = {
    *SCENE_KEYS,
    "paginate", "header", "footer", "theme", "size", "backgroundposition", "backgroundrepeat",
    "backgroundsize", "style", "headingdivider", "math", "lang", "title", "description", "author",
}  # fmt: skip
IMAGE_KEYWORDS = re.compile(
    r"^(bg|fit|cover|contain|auto|left|right|vertical|sepia|grayscale|invert|blur|brightness|contrast"
    r"|drop-shadow|hue-rotate|opacity|saturate|\d+%|(w|h|width|height|blur|sepia|brightness|contrast"
    r"|opacity|saturate|grayscale|invert|hue-rotate|drop-shadow)(:\S+)?)$",
    re.I,
)
FENCE = re.compile(r"^\s*(```+|~~~+)")
_SEPARATOR = re.compile(r"^---\s*$")
_IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
_DIRECTIVE_LINE = re.compile(r"^\s*(?P<local>_?)(?P<key>[A-Za-z]+)\s*:\s*(?P<value>.*?)\s*$")
_URL = re.compile(r"^url\((['\"]?)(.*)\1\)$")


def _front_matter(text: str) -> tuple[dict[str, Any], str]:
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not match:
        return {}, text
    raw = match[1]
    data = yaml.safe_load(raw) or {}
    if not isinstance(data, dict):
        data = {}
    size = re.search(r"^size\s*:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", raw, re.M)  # YAML would read 16:9 as 969
    if size:
        data["size"] = size[1]
    return data, text[match.end() :]


def _convert_front(marp: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key in KEPT:
        if key in marp and marp[key] is not None:
            out[key] = str(marp[key])
    if out.get("size") == "4:3":
        out["size"] = "1440x1080"
    theme = marp.get("theme")
    if isinstance(theme, str) and theme in available("framedown.themes"):
        out["theme"] = theme
    style = {
        name: str(marp[key])
        for key, name in (("backgroundColor", "background"), ("color", "color"))
        if marp.get(key)
    }
    if style:
        out["style"] = style
    return out


def split_slides(body: str) -> list[list[str]]:
    slides: list[list[str]] = [[]]
    fence: str | None = None
    for line in body.split("\n"):
        marker = FENCE.match(line)
        if marker and (fence is None or marker[1].startswith(fence)):
            fence = None if fence else marker[1][:3]
        if fence is None and not marker and _SEPARATOR.match(line):
            slides.append([])
            continue
        slides[-1].append(line)
    return slides


def _directives(content: str) -> list[tuple[bool, str, str]] | None:
    """``[(local, key, value)]`` when every line of the comment is a Marp directive."""
    pairs: list[tuple[bool, str, str]] = []
    for line in content.strip().splitlines():
        if not line.strip():
            continue
        match = _DIRECTIVE_LINE.match(line)
        if match is None or match["key"].lower() not in MARP_KEYS:
            return None
        pairs.append((bool(match["local"]), match["key"].lower(), match["value"].strip().strip("'\"")))
    return pairs or None


def _image(match: re.Match[str]) -> str:
    alt = " ".join(word for word in match[1].split() if not IMAGE_KEYWORDS.match(word))
    return f"![{alt}]({match[2]})"


def _value(key: str, value: str) -> str | None:
    if key == "transition":
        name = value.split(maxsplit=1)[0] if value.split() else ""
        return value if name in TRANSITIONS else None
    if key == "backgroundimage":
        url = _URL.match(value)
        value = url[2] if url else value
    return f'"{value}"' if "," in value else value


def _convert_slide(lines: list[str], carried: dict[str, str]) -> list[str]:
    local: dict[str, str] = {}
    notes: list[str] = []
    out: list[str] = []
    fence: str | None = None
    i = 0
    while i < len(lines):
        line = lines[i]
        marker = FENCE.match(line)
        if marker and (fence is None or marker[1].startswith(fence)):
            fence = None if fence else marker[1][:3]
            out.append(line)
            i += 1
            continue
        if fence is None and line.lstrip().startswith("<!--"):
            chunk = [line]
            while "-->" not in chunk[-1] and i + 1 < len(lines):
                i += 1
                chunk.append(lines[i])
            text = "\n".join(chunk)
            start, end = text.index("<!--") + 4, text.rindex("-->")
            inner = text[start:end]
            pairs = _directives(inner)
            if pairs is None:
                note = " ".join(inner.split())
                if note:
                    notes.append(note)
            else:
                for is_local, key, value in pairs:
                    if key not in SCENE_KEYS:
                        continue
                    converted = _value(key, value)
                    if converted is None:
                        continue
                    (local if is_local else carried)[SCENE_KEYS[key]] = converted
            i += 1
            continue
        out.append(_IMAGE.sub(_image, line) if fence is None else line)
        i += 1
    directive = {**carried, **local}
    if notes:  # the notes become narration: let the scene last as long as it (REQ-EXP-005)
        directive["duration"] = "auto"
    while out and not out[0].strip():
        out.pop(0)
    while out and not out[-1].strip():
        out.pop()
    head = [f"<!-- {', '.join(f'{k}: {v}' for k, v in directive.items())} -->"] if directive else []
    tail = ["", f"> [!SAY] {note}"] if (note := " ".join(notes)) else []
    return head + out + tail


def marp_to_framedown(text: str) -> str:
    """framedown Markdown for the Marp deck ``text``."""
    marp, body = _front_matter(text.replace("\r\n", "\n"))
    front = _convert_front(marp)
    carried: dict[str, str] = {}
    slides = [_convert_slide(lines, carried) for lines in split_slides(body)]
    slides = [s for s in slides if any(line.strip() for line in s)]
    parts = []
    if front:
        parts.append("---\n" + yaml.safe_dump(front, sort_keys=False, allow_unicode=True) + "---\n")
    parts.append("\n---\n\n".join("\n".join(s) + "\n" for s in slides))
    return "".join(parts)
