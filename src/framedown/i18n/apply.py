"""A `Video` in another language: catalog texts on screen and in narration (REQ-I18N-003)."""

import re
from html import unescape
from typing import Any

from framedown.i18n.catalog import Source, sync_catalog, translatable
from framedown.parse.elements import render_inline
from framedown.spec.models import Diagnostic, Element, Narration, Scene, Video


def _texts(video: Video, lang: str) -> tuple[dict[str, str], list[Diagnostic]]:
    catalog, path = sync_catalog(video, lang)
    lines = {e.id: e.line for s in video.scenes for e in s.elements}
    texts: dict[str, str] = {}
    diagnostics: list[Diagnostic] = []
    for source in translatable(video, lang):
        text = catalog.entries[source.id].text
        if text.strip():
            texts[source.id] = text
            continue
        texts[source.id] = source.text
        diagnostics.append(_missing(video, source, lang, str(path), lines))
    return texts, diagnostics


def _missing(video: Video, source: Source, lang: str, file: str, lines: dict[str, int]) -> Diagnostic:
    scene = source.id.split("-", 1)[0]
    element = source.id.rsplit("-", 1)[0] if source.id not in lines else source.id
    return Diagnostic(
        code="FD-W401",
        severity="warning",
        message=f"no {lang} text for {source.id} in {file}; using the source text",
        file=video.source_path,
        line=lines.get(element),
        scene=scene,
    )


def _element(element: Element, texts: dict[str, str]) -> Element:
    update: dict[str, Any] = {}
    if element.id in texts:
        text = texts[element.id]
        html = render_inline(text)
        update |= {"text": _plain(html, text), "html": html}
    if element.items:
        items = []
        for item in element.items:
            if item.id not in texts:
                items.append(item)
                continue
            html = render_inline(texts[item.id])
            items.append(item.model_copy(update={"text": _plain(html, texts[item.id]), "html": html}))
        update["items"] = items
    if element.table is not None:
        table = element.table
        header = [texts.get(f"{element.id}-h{j}", cell) for j, cell in enumerate(table.header, start=1)]
        rows = [
            [texts.get(f"{element.id}-r{i}c{j}", cell) for j, cell in enumerate(row, start=1)]
            for i, row in enumerate(table.rows, start=1)
        ]
        update["table"] = table.model_copy(update={"header": header, "rows": rows})
    return element.model_copy(update=update) if update else element


def _plain(html: str, fallback: str) -> str:
    """Plain text of a translated inline Markdown string (what layouts and checks read)."""

    text = unescape(re.sub(r"<[^>]+>", "", html)).strip()
    return text or fallback


def _scene(scene: Scene, texts: dict[str, str], lang: str) -> Scene:
    elements = [_element(e, texts) for e in scene.elements]
    narration = dict(scene.narration)
    key = f"{scene.id}-say"
    if key in texts and lang not in narration:
        source = scene.narration[next(iter(scene.narration))]
        narration[lang] = Narration(id=f"{key}-{lang}", lang=lang, text=texts[key], line=source.line)
    return scene.model_copy(update={"elements": elements, "narration": narration})


def localize(video: Video, lang: str) -> tuple[Video, list[Diagnostic]]:
    """Return ``video`` with ``lang`` texts applied (source text + ``FD-W401`` when missing)."""
    if lang == video.lang:
        return video, []
    texts, diagnostics = _texts(video, lang)
    scenes = [_scene(scene, texts, lang) for scene in video.scenes]
    return video.model_copy(update={"scenes": scenes}), diagnostics
