"""Export a framedown source as a Marp deck (REQ-EXP-004): one slide per scene, narration as notes.

The conversion works on the source text so inline Markdown survives: front matter becomes Marp
front matter, scene directives become local directives (``_class``, ``_transition``,
``_backgroundColor``/``_backgroundImage``, ``_color``; framedown-only keys are dropped), element
attribute blocks are removed, and source-language ``[!SAY]`` blocks become presenter notes.
"""

import re
from pathlib import Path
from typing import Any

import yaml

from framedown.importers.marp import FENCE, split_slides
from framedown.parse.attrs import parse_attr_tokens
from framedown.parse.directives import comment_text, split_pairs, unquote

_TRAILING_ATTRS = re.compile(r"\s*\{([^{}]*)\}\s*$")
_SAY = re.compile(r"^>\s*\[!SAY(?::(?P<lang>[A-Za-z-]+))?\]\s*(?P<text>.*)$")
_LOCAL = {"class": "_class", "transition": "_transition", "color": "_color"}
_IMAGE_BG = re.compile(r"\.(png|jpe?g|gif|webp|svg|avif)$|^url\(", re.I)


def _front(text: str) -> tuple[dict[str, Any], str]:
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not match:
        return {"marp": True}, text
    raw = match[1]
    data = yaml.safe_load(raw) or {}
    out: dict[str, Any] = {"marp": True}
    if data.get("title"):
        out["title"] = str(data["title"])
    size = re.search(r"^size\s*:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", raw, re.M)
    if size and size[1] in {"16:9", "4:3"}:
        out["size"] = size[1]
    style = data.get("style") or {}
    if isinstance(style, dict):
        if style.get("background"):
            out["backgroundColor"] = str(style["background"])
        if style.get("color"):
            out["color"] = str(style["color"])
    if data.get("lang"):
        out["lang"] = str(data["lang"])
    return out, text[match.end() :]


def _directive_lines(inner: str) -> list[str]:
    out: list[str] = []
    for pair in split_pairs(inner):
        key, sep, value = pair.partition(":")
        key, value = key.strip(), unquote(value)
        if not sep:
            continue
        if key == "bg":
            name = "_backgroundImage" if _IMAGE_BG.search(value) else "_backgroundColor"
            value = value if name == "_backgroundColor" or value.startswith("url(") else f"url({value})"
            out.append(f"<!-- {name}: {value} -->")
        elif key in _LOCAL:
            out.append(f"<!-- {_LOCAL[key]}: {value} -->")
    return out


def _strip_attrs(line: str) -> str:
    """Remove a trailing framedown attribute block such as ``{enter=blur}``."""
    attrs = _TRAILING_ATTRS.search(line)
    if attrs and parse_attr_tokens(attrs[1]) is not None:
        return line[: attrs.start()]
    return line


def _slide(lines: list[str], lang: str) -> list[str]:
    while lines and not lines[0].strip():
        lines = lines[1:]
    head: list[str] = []
    comment = comment_text(lines)
    if comment is not None:
        inner, consumed = comment
        head = _directive_lines(inner)
        lines = lines[consumed:]
    body: list[str] = []
    notes: list[str] = []
    fence: str | None = None
    narration: str | None = None  # "keep" or "drop" while inside a [!SAY] blockquote
    for line in lines:
        marker = FENCE.match(line)
        if marker and (fence is None or marker[1].startswith(fence)):
            fence = None if fence else marker[1][:3]
            body.append(line)
            narration = None
            continue
        if fence is not None:
            body.append(line)
            continue
        say = _SAY.match(line.strip())
        if say:
            narration = "keep" if say["lang"] is None or say["lang"].lower() == lang.lower() else "drop"
            if narration == "keep":
                notes.append(say["text"].strip())
            continue
        if narration and line.lstrip().startswith(">"):
            if narration == "keep":
                notes[-1] = f"{notes[-1]} {line.lstrip()[1:].strip()}".strip()
            continue
        narration = None
        body.append(_strip_attrs(line))
    while body and not body[-1].strip():
        body.pop()
    notes_out = [
        f"<!-- {note.replace('--', '‐‐')} -->" for note in notes if note
    ]  # "--" cannot end the comment
    return [*head, *([""] if head else []), *body, *([""] if notes_out else []), *notes_out]


def write_marp(source: str, out_dir: Path, *, lang: str) -> Path:
    front, body = _front(source.replace("\r\n", "\n"))
    slides = [_slide(lines, lang) for lines in split_slides(body)]
    slides = [s for s in slides if any(line.strip() for line in s)]
    text = "---\n" + yaml.safe_dump(front, sort_keys=False, allow_unicode=True) + "---\n\n"
    text += "\n\n---\n\n".join("\n".join(s) for s in slides) + "\n"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "deck.md"
    path.write_text(text, encoding="utf-8")
    return path
