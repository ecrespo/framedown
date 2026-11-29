"""Markdown blocks of one scene → elements (REQ-PARSE-002, API §A.5)."""

import math
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.token import Token

from framedown.mermaid import MermaidError
from framedown.mermaid import parse as parse_mermaid
from framedown.parse.attrs import Attrs, parse_attr_tokens, split_trailing_attrs
from framedown.parse.directives import ValueParseError, parse_enter
from framedown.spec.models import CodeBlock, Diagnostic, Element, ListItem, Table

VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov", ".m4v"}
_IMAGE_ONLY = re.compile(
    r'^!\[(?P<alt>[^\]]*)\]\((?P<src>[^)\s]+)(?:\s+"[^"]*")?\)\s*(?:\{(?P<attrs>[^{}]*)\})?\s*$'
)
_ALERT = re.compile(r"^\[!SAY(?::(?P<lang>[A-Za-z]{2,3}(?:-[A-Za-z0-9]+)*))?\]\s*", re.IGNORECASE)
_COMMENT = re.compile(r"^\s*<!--.*?-->\s*$", re.DOTALL)
KENBURNS = {"true", "in", "out", "left", "right"}
_STEP = re.compile(r"^(?P<a>\d+)(?:-(?P<b>\d+))?$")
_INFO = re.compile(r"^(?P<lang>[^\s{]*)\s*(?:\{(?P<attrs>[^{}]*)\})?\s*$")


def markdown() -> MarkdownIt:
    return MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"])


_MD = markdown()


@dataclass
class RawNarration:
    lang: str | None
    text: str
    line: int


@dataclass
class Extraction:
    elements: list[Element] = field(default_factory=list)
    narration: list[RawNarration] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)


def plain_text(inline: str) -> str:
    tokens = _MD.parseInline(inline)
    parts: list[str] = []
    for token in tokens:
        for child in token.children or []:
            if child.type in {"text", "code_inline"}:
                parts.append(child.content)
            elif child.type in {"softbreak", "hardbreak"}:
                parts.append(" ")
            elif child.type == "image":
                parts.append(child.content)
    return "".join(parts).strip()


def render_inline(text: str) -> str:
    return str(_MD.renderInline(text)).strip()


class _Builder:
    def __init__(self, scene_id: str, first_line: int, file: str | None) -> None:
        self.scene_id = scene_id
        self.first_line = first_line
        self.file = file
        self.result = Extraction()
        self.headline_seen = False
        self.kicker_seen = False

    def line(self, token: Token) -> int:
        return self.first_line + (token.map[0] if token.map else 0)

    def diag(self, code: str, message: str, line: int) -> None:
        severity = "error" if code.startswith("FD-E") else "warning"
        self.result.diagnostics.append(
            Diagnostic(
                code=code, severity=severity, message=message, file=self.file, line=line, scene=self.scene_id
            )
        )

    def common(self, attrs: Attrs | None, line: int) -> dict[str, Any]:
        if attrs is None:
            return {}
        out: dict[str, Any] = {"classes": attrs.classes}
        values = dict(attrs.values)
        if "enter" in values:
            try:
                out["enter"] = parse_enter(values.pop("enter"))
            except ValueParseError as err:
                self.diag(err.code, str(err), line)
        if "at" in values:
            raw = values.pop("at")
            try:
                at = float(raw)
                if at < 0:
                    raise ValueError
                out["at"] = at
            except ValueError:
                self.diag("FD-E013", f"invalid at={raw!r}; expected seconds ≥ 0", line)
        out["attrs"] = values
        if attrs.id:
            out["id"] = attrs.id
        return out

    def add(self, **fields: Any) -> None:
        number = len(self.result.elements) + 1
        fields.setdefault("id", f"{self.scene_id}-e{number}")
        self.result.elements.append(Element.model_validate(fields))

    def heading(self, open_tok: Token, inline: Token) -> None:
        level = int(open_tok.tag[1])
        line = self.line(open_tok)
        text, attrs = split_trailing_attrs(inline.content)
        if level == 1 and not self.headline_seen:
            role, self.headline_seen = "headline", True
        elif level == 2 and not self.headline_seen and not self.kicker_seen:
            role, self.kicker_seen = "kicker", True
        else:
            role = "body"
        self.add(
            kind="heading",
            role=role,
            level=level,
            line=line,
            text=plain_text(text),
            html=render_inline(text),
            **self.common(attrs, line),
        )

    def paragraph(self, open_tok: Token, inline: Token, role: str = "body") -> None:
        line = self.line(open_tok)
        image = _IMAGE_ONLY.match(inline.content.strip())
        if image and role == "body":
            attrs = parse_attr_tokens(image["attrs"]) if image["attrs"] else None
            src = image["src"]
            kind = "video" if PurePosixPath(src).suffix.lower() in VIDEO_EXTENSIONS else "image"
            extra = self.common(attrs, line)
            if kind == "video":
                self.check_video(extra.get("attrs", {}), line)
            kenburns = extra.get("attrs", {}).get("kenburns")
            if kenburns is not None and kenburns not in KENBURNS:
                self.diag("FD-E013", f"invalid kenburns={kenburns!r}; expected in, out, left or right", line)
            self.add(kind=kind, line=line, src=src, alt=image["alt"], **extra)
            return
        text, attrs = split_trailing_attrs(inline.content)
        self.add(
            kind="paragraph",
            role=role,
            line=line,
            text=plain_text(text),
            html=render_inline(text),
            **self.common(attrs, line),
        )

    def bullet_list(self, tokens: list[Token], start: int, end: int) -> None:
        open_tok = tokens[start]
        number = len(self.result.elements) + 1
        element_id = f"{self.scene_id}-e{number}"
        items: list[ListItem] = []
        depth = 0
        for index in range(start + 1, end):
            token = tokens[index]
            if token.type in {"bullet_list_open", "ordered_list_open"}:
                depth += 1
            elif token.type in {"bullet_list_close", "ordered_list_close"}:
                depth -= 1
            elif token.type == "inline" and depth == 0 and tokens[index - 1].type == "paragraph_open":
                line = self.line(tokens[index - 1])
                text, attrs = split_trailing_attrs(token.content)
                extra = self.common(attrs, line)
                extra.pop("id", None)
                items.append(
                    ListItem(
                        id=f"{element_id}-i{len(items) + 1}",
                        text=plain_text(text),
                        html=render_inline(text),
                        line=line,
                        **extra,
                    )
                )
        self.add(
            id=element_id,
            kind="list",
            line=self.line(open_tok),
            items=items,
            text=" ".join(i.text for i in items),
            attrs={"ordered": "true"} if open_tok.type == "ordered_list_open" else {},
        )

    def fence(self, token: Token) -> None:
        line = self.line(token)
        info = _INFO.match(token.info.strip()) if token.info else None
        lang = info["lang"] if info else token.info.strip()
        attrs = parse_attr_tokens(info["attrs"]) if info and info["attrs"] else None
        kind = "mermaid" if lang == "mermaid" else "code"
        extra = self.common(attrs, line)
        raw_steps = extra.get("attrs", {}).pop("steps", None)
        steps = self.steps(raw_steps, token.content, line) if raw_steps is not None else []
        if kind == "mermaid":
            try:
                parse_mermaid(token.content)
            except MermaidError as err:
                self.diag("FD-E008", str(err), line + err.line)
        self.add(
            kind=kind,
            line=line,
            code=CodeBlock(lang=lang, source=token.content, steps=steps),
            text=token.content,
            **extra,
        )

    def check_video(self, values: dict[str, str], line: int) -> None:
        """API A.5.4: ``start`` ≥ 0, ``duration`` > 0, ``muted``/``loop`` flags; else FD-E013."""
        for key, positive in (("start", False), ("duration", True)):
            if key in values:
                try:
                    number = float(values[key])
                    if number < 0 or (positive and number == 0) or not math.isfinite(number):
                        raise ValueError
                except ValueError:
                    bound = "> 0" if positive else "≥ 0"
                    self.diag("FD-E013", f"invalid {key}={values[key]!r}; expected seconds {bound}", line)
        for key in ("muted", "loop"):
            if key in values and values[key] not in {"true", "false"}:
                self.diag("FD-E013", f"invalid {key}={values[key]!r}; it is a flag", line)

    def steps(self, raw: str, source: str, line: int) -> list[tuple[int, int]]:
        """``"1-3,5"`` → ``[(1, 3), (5, 5)]``; ranges outside the block fail with FD-E007."""
        count = len(source.rstrip("\n").split("\n")) if source.strip() else 0
        out: list[tuple[int, int]] = []
        for part in raw.split(","):
            match = _STEP.match(part.strip())
            if match is None:
                self.diag("FD-E007", f"invalid code step {part.strip()!r}; expected a-b", line)
                return []
            first = int(match["a"])
            last = int(match["b"]) if match["b"] else first
            if not 1 <= first <= last <= count:
                self.diag("FD-E007", f"code step {first}-{last} is outside the block (lines 1-{count})", line)
                return []
            out.append((first, last))
        return out

    def table(self, tokens: list[Token], start: int, end: int) -> None:
        header: list[str] = []
        rows: list[list[str]] = []
        row_lines: list[int] = []
        section = ""
        for index in range(start + 1, end):
            token = tokens[index]
            if token.type in {"thead_open", "tbody_open"}:
                section = token.type
            elif token.type == "tr_open" and section == "tbody_open":
                rows.append([])
                row_lines.append(self.line(token))
            elif token.type == "inline":
                cell = plain_text(token.content)
                (header if section == "thead_open" else rows[-1]).append(cell)
        self.add(
            kind="table",
            line=self.line(tokens[start]),
            table=Table(header=header, rows=rows, row_lines=row_lines),
            text=" ".join(" ".join(r) for r in [header, *rows]),
        )

    def blockquote(self, tokens: list[Token], start: int, end: int) -> None:
        inlines = [(tokens[i - 1], tokens[i]) for i in range(start + 1, end) if tokens[i].type == "inline"]
        if not inlines:
            return
        _first_open, first = inlines[0]
        alert = _ALERT.match(first.content)
        if alert:
            body = first.content[alert.end() :].strip()
            texts = [body] if body else []
            texts += [inline.content.strip() for _, inline in inlines[1:]]
            text = " ".join(plain_text(t) for t in texts if t)
            lang = alert["lang"].lower() if alert["lang"] else None
            self.result.narration.append(RawNarration(lang=lang, text=text, line=self.line(tokens[start])))
            return
        for open_tok, inline in inlines:
            self.paragraph(open_tok, inline, role="quote")

    def html(self, token: Token) -> None:
        if _COMMENT.match(token.content):
            return
        self.add(kind="html", line=self.line(token), html=token.content)


def _close_index(tokens: list[Token], start: int) -> int:
    depth = 0
    for index in range(start, len(tokens)):
        depth += tokens[index].nesting
        if depth == 0:
            return index
    return len(tokens) - 1


def extract_elements(text: str, *, scene_id: str, first_line: int, file: str | None) -> Extraction:
    builder = _Builder(scene_id, first_line, file)
    tokens = _MD.parse(text)
    index = 0
    while index < len(tokens):
        token = tokens[index]
        end = _close_index(tokens, index) if token.nesting == 1 else index
        match token.type:
            case "heading_open":
                builder.heading(token, tokens[index + 1])
            case "paragraph_open":
                builder.paragraph(token, tokens[index + 1])
            case "bullet_list_open" | "ordered_list_open":
                builder.bullet_list(tokens, index, end)
            case "fence" | "code_block":
                builder.fence(token)
            case "table_open":
                builder.table(tokens, index, end)
            case "blockquote_open":
                builder.blockquote(tokens, index, end)
            case "html_block":
                builder.html(token)
        index = end + 1
    return builder.result


def infer_layout(elements: list[Element]) -> str:
    kinds = {e.kind for e in elements}
    for kind, layout in (
        ("table", "bars"),
        ("code", "code"),
        ("mermaid", "mermaid"),
        ("image", "media"),
        ("video", "media"),
        ("list", "list"),
    ):
        if kind in kinds:
            return layout
    return "title"
