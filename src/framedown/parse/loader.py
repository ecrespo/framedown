"""Assemble a `Video` from Markdown text (REQ-PARSE-001)."""

import math
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from framedown.parse.directives import parse_directives
from framedown.parse.elements import extract_elements, infer_layout
from framedown.parse.frontmatter import normalize, parse_front_matter
from framedown.parse.scenes import RawScene, split_scenes
from framedown.spec.errors import FormatError
from framedown.spec.models import Diagnostic, Narration, Transition, Video

CHART_LAYOUTS = {"bars", "line", "donut"}


@dataclass
class ParseResult:
    video: Video | None
    diagnostics: list[Diagnostic] = field(default_factory=list)

    @property
    def errors(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "error"]


def parse_number(text: str) -> float:
    value = float(text.strip().removesuffix("%").replace("_", ""))
    if not math.isfinite(value):
        raise ValueError(f"{text!r} is not a finite number")
    return value


class _Loader:
    def __init__(self, file: str | None) -> None:
        self.file = file
        self.diagnostics: list[Diagnostic] = []

    def error(self, code: str, message: str, line: int | None, scene: str | None = None) -> None:
        self.diagnostics.append(
            Diagnostic(code=code, severity="error", message=message, file=self.file, line=line, scene=scene)
        )

    def scene(self, raw: RawScene, index: int, defaults: dict[str, Any]) -> dict[str, Any]:
        lines = raw.lines
        first = next((i for i, line in enumerate(lines) if line.strip()), 0)
        directives = parse_directives(lines[first:], first_line=raw.line + first, file=self.file)
        values: dict[str, Any] = {}
        style: dict[str, str] = {}
        extra: dict[str, str] = {}
        if directives is not None:
            self.diagnostics.extend(directives.diagnostics)
            values, style, extra = directives.values, directives.style, directives.extra
            for offset in range(first, first + directives.consumed):
                lines[offset] = ""
        scene_id = values.get("id", f"s{index}")
        extraction = extract_elements(
            "\n".join(lines), scene_id=scene_id, first_line=raw.line, file=self.file
        )
        self.diagnostics.extend(extraction.diagnostics)
        layout = values.get("layout") or infer_layout(extraction.elements)
        narration: dict[str, Narration] = {}
        for item in extraction.narration:
            lang = item.lang or defaults["lang"]
            nid = f"{scene_id}-say" if item.lang is None else f"{scene_id}-say-{lang}"
            narration[lang] = Narration(id=nid, lang=lang, text=item.text, line=item.line)
        element_ids = Counter(e.id for e in extraction.elements)
        for element in extraction.elements:
            if element_ids[element.id] > 1:
                self.error("FD-E009", f"duplicate element id {element.id!r}", element.line, scene_id)
                element_ids[element.id] = 0
        if layout in CHART_LAYOUTS:
            self.check_chart(extraction.elements, scene_id, raw.line + first, every=layout == "line")
        return {
            "id": scene_id,
            "index": index,
            "line": raw.line + first,
            "layout": layout,
            "duration": values.get("duration", defaults["duration"]),
            "transition": values.get("transition", defaults["transition"]),
            "enter": values.get("enter", defaults["enter"]),
            "classes": values.get("classes", []),
            "style": style,
            "elements": extraction.elements,
            "narration": narration,
            "extra": extra,
        }

    def check_chart(self, elements: list[Any], scene_id: str, line: int, *, every: bool = False) -> None:
        tables = [e for e in elements if e.kind == "table" and e.table is not None]
        if not tables:
            self.error("FD-E013", "chart layouts need a two-column table", line, scene_id)
            return
        table = tables[0].table
        for row, row_line in zip(table.rows, table.row_lines, strict=True):
            cells = row[1:4] if every else row[1:2]
            for value in cells or [""]:
                try:
                    parse_number(value)
                except ValueError:
                    self.error("FD-E006", f"chart value {value!r} is not a number", row_line, scene_id)
                    break


def parse_document(text: str, *, file: str | None = None, base_dir: Path | None = None) -> ParseResult:
    loader = _Loader(file)
    text = normalize(text)
    front = parse_front_matter(text, file=file)
    loader.diagnostics.extend(front.diagnostics)
    data = dict(front.data)
    defaults = {
        "lang": data.get("lang", "en"),
        "duration": data.get("duration", 5.0),
        "transition": data.get("transition", Transition()),
        "enter": data.get("enter", "rise"),
    }
    raw_scenes = split_scenes(front.body, start_line=front.body_line)
    if not raw_scenes:
        loader.error("FD-E013", "the document has no scenes", front.body_line)
    scenes = [loader.scene(raw, i, defaults) for i, raw in enumerate(raw_scenes, start=1)]
    seen: set[str] = set()
    for scene in scenes:
        if scene["id"] in seen:
            loader.error("FD-E009", f"duplicate scene id {scene['id']!r}", scene["line"], scene["id"])
        seen.add(scene["id"])
    if file and "title" not in data:
        data["title"] = Path(file).stem
    data.update(scenes=scenes, source_path=file, base_dir=str(base_dir) if base_dir else ".")
    if any(d.severity == "error" for d in loader.diagnostics):
        return ParseResult(None, loader.diagnostics)
    try:
        video = Video.model_validate(data)
    except ValidationError as err:
        for problem in err.errors():
            where = ".".join(str(p) for p in problem["loc"])
            loader.error("FD-E013", f"{where}: {problem['msg']}", 1)
        return ParseResult(None, loader.diagnostics)
    return ParseResult(video, loader.diagnostics)


def loads(text: str, *, base_dir: Path | None = None, file: str | None = None) -> Video:
    result = parse_document(text, file=file, base_dir=base_dir)
    if result.video is None:
        raise FormatError(result.errors)
    return result.video


def load(path: str | Path) -> Video:
    path = Path(path)
    return loads(path.read_text(encoding="utf-8"), base_dir=path.parent, file=str(path))
