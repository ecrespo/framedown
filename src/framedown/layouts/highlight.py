"""Per-line syntax highlighting with inline theme colors (REQ-LAY-009)."""

from html import escape
from typing import Any

from pygments.lexers import get_lexer_by_name
from pygments.lexers.special import TextLexer
from pygments.token import _TokenType
from pygments.util import ClassNotFound


def _color(ttype: _TokenType, palette: dict[str, str]) -> str | None:
    current: _TokenType | None = ttype
    while current is not None:
        name = str(current).removeprefix("Token.").removeprefix("Token").replace("Literal.", "")
        if name in palette:
            return palette[name]
        current = current.parent
    return palette.get("Text")


def highlight(source: str, lang: str, theme: Any) -> str:
    try:
        lexer = get_lexer_by_name(lang) if lang else TextLexer()
    except ClassNotFound:
        lexer = TextLexer()
    palette: dict[str, str] = theme.code_style()
    lines: list[list[str]] = [[]]
    for ttype, value in lexer.get_tokens(source):
        color = _color(ttype, palette)
        for index, part in enumerate(value.split("\n")):
            if index:
                lines.append([])
            if part:
                text = escape(part, quote=False)
                lines[-1].append(f'<span style="color:{color}">{text}</span>' if color else text)
    if lines and not lines[-1]:
        lines.pop()
    return "".join(
        f'<span class="fd-line" data-line="{n}">{"".join(parts)}\n</span>'
        for n, parts in enumerate(lines, start=1)
    )
