"""`i18n/<lang>.yaml` translation catalogs (data model §3.2, REQ-I18N-001)."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from framedown.spec.models import Video

HEADER = "# framedown translation catalog — edit `text`; set origin: human to protect an entry\n"
NUMERIC = re.compile(r"[\d\s.,%+\-−$€£¥×x/:]*")
TEXT_KINDS = {"heading", "paragraph"}

Kind = Literal["narration", "text"]


def short_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


@dataclass(frozen=True)
class Source:
    id: str
    kind: Kind
    text: str


class Entry(BaseModel):
    model_config = ConfigDict(extra="ignore")

    kind: Kind
    source: str
    source_hash: str
    text: str = ""
    origin: Literal["machine", "human"] = "machine"
    machine_hash: str | None = None


class Catalog(BaseModel):
    model_config = ConfigDict(extra="ignore")

    lang: str
    source_lang: str
    entries: dict[str, Entry] = Field(default_factory=dict)
    stale: dict[str, Entry] = Field(default_factory=dict)


def is_protected(entry: Entry) -> bool:
    """Human entries, and machine entries whose text was edited, are never overwritten."""
    if entry.origin == "human":
        return True
    return bool(entry.text) and short_hash(entry.text) != entry.machine_hash


def needs_text(entry: Entry, current_hash: str) -> bool:
    """Empty, or machine-made for an older source text."""
    if is_protected(entry):
        return False
    return not entry.text or entry.source_hash != current_hash


def _translatable_cell(text: str) -> bool:
    return bool(text.strip()) and NUMERIC.fullmatch(text) is None


def translatable(video: Video, lang: str) -> list[Source]:
    """Every text of ``video`` to translate into ``lang``, in document order."""
    found: list[Source] = []
    for scene in video.scenes:
        source_narration = scene.narration.get(video.lang)
        if source_narration is not None and lang not in scene.narration:
            found.append(Source(f"{scene.id}-say", "narration", source_narration.text))
        for element in scene.elements:
            if element.kind in TEXT_KINDS and element.text.strip():
                found.append(Source(element.id, "text", element.text))
            elif element.kind == "list":
                found += [Source(item.id, "text", item.text) for item in element.items if item.text.strip()]
            elif element.kind == "table" and element.table is not None:
                for j, cell in enumerate(element.table.header, start=1):
                    if _translatable_cell(cell):
                        found.append(Source(f"{element.id}-h{j}", "text", cell))
                for i, row in enumerate(element.table.rows, start=1):
                    for j, cell in enumerate(row, start=1):
                        if _translatable_cell(cell):
                            found.append(Source(f"{element.id}-r{i}c{j}", "text", cell))
    return found


def merge(catalog: Catalog, sources: list[Source]) -> Catalog:
    """Add missing ids (empty text), keep known ones, move vanished ids under ``stale``."""
    entries: dict[str, Entry] = {}
    stale = dict(catalog.stale)
    for source in sources:
        known = catalog.entries.get(source.id) or stale.pop(source.id, None)
        entries[source.id] = known or Entry(
            kind=source.kind, source=source.text, source_hash=short_hash(source.text)
        )
    for key, entry in catalog.entries.items():
        if key not in entries:
            stale[key] = entry
    return catalog.model_copy(update={"entries": entries, "stale": dict(sorted(stale.items()))})


def catalog_path(video: Video, lang: str) -> Path:
    return Path(video.base_dir) / "i18n" / f"{lang}.yaml"


def load_catalog(path: Path, *, lang: str, source_lang: str) -> Catalog:
    if not path.is_file():
        return Catalog(lang=lang, source_lang=source_lang)
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    data.setdefault("lang", lang)
    data.setdefault("source_lang", source_lang)
    data["entries"] = data.get("entries") or {}
    data["stale"] = data.get("stale") or {}
    return Catalog.model_validate(data)


def save_catalog(catalog: Catalog, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = catalog.model_dump(mode="json")
    if not data["stale"]:
        del data["stale"]
    body = yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=100)
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def sync_catalog(video: Video, lang: str) -> tuple[Catalog, Path]:
    """Load, merge with the current sources and save ``i18n/<lang>.yaml``."""
    path = catalog_path(video, lang)
    catalog = merge(load_catalog(path, lang=lang, source_lang=video.lang), translatable(video, lang))
    save_catalog(catalog, path)
    return catalog, path
