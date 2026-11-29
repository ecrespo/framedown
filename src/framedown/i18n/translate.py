"""Filling catalogs: translator output or agent-provided texts (REQ-I18N-002, REQ-MCP-007)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from framedown.i18n.catalog import (
    Catalog,
    Entry,
    Source,
    is_protected,
    needs_text,
    save_catalog,
    short_hash,
    sync_catalog,
    translatable,
)
from framedown.i18n.translators import Translator
from framedown.spec.errors import FormatError
from framedown.spec.models import Diagnostic, Video


@dataclass(frozen=True)
class CatalogUpdate:
    lang: str
    path: Path
    filled: int
    kept_human: int
    unknown: list[str] = field(default_factory=list)


def check_targets(video: Video, langs: Sequence[str]) -> list[str]:
    targets = [lang for lang in video.languages if lang != video.lang]
    bad = [lang for lang in langs if lang not in targets]
    if bad:
        listed = ", ".join(targets) or "none"
        raise FormatError(
            [
                Diagnostic(
                    code="FD-E013",
                    severity="error",
                    message=f"cannot translate into {', '.join(bad)}: target languages in `languages` are {listed}",
                    file=video.source_path,
                )
            ]
        )
    return list(langs)


def pending(video: Video, lang: str) -> tuple[Catalog, Path, list[Source]]:
    """Sync ``i18n/<lang>.yaml`` and return the sources whose entry needs a text."""
    catalog, path = sync_catalog(video, lang)
    todo = [s for s in translatable(video, lang) if needs_text(catalog.entries[s.id], short_hash(s.text))]
    return catalog, path, todo


def _write(
    catalog: Catalog, path: Path, sources: Mapping[str, Source], texts: Mapping[str, str]
) -> CatalogUpdate:
    entries = dict(catalog.entries)
    filled = 0
    unknown: list[str] = []
    for key, text in texts.items():
        source = sources.get(key)
        if source is None or key not in entries:
            unknown.append(key)
            continue
        if is_protected(entries[key]) or not text.strip():
            continue
        entries[key] = Entry(
            kind=source.kind,
            source=source.text,
            source_hash=short_hash(source.text),
            text=text,
            origin="machine",
            machine_hash=short_hash(text),
        )
        filled += 1
    updated = catalog.model_copy(update={"entries": entries})
    save_catalog(updated, path)
    kept = sum(is_protected(e) for e in updated.entries.values())
    return CatalogUpdate(lang=catalog.lang, path=path, filled=filled, kept_human=kept, unknown=unknown)


def apply_texts(video: Video, lang: str, texts: Mapping[str, str]) -> CatalogUpdate:
    """Write ``{id: text}`` as machine entries; protected entries are left alone."""
    check_targets(video, [lang])
    catalog, path = sync_catalog(video, lang)
    sources = {s.id: s for s in translatable(video, lang)}
    return _write(catalog, path, sources, texts)


def translate_video(video: Video, langs: Sequence[str], translator: Translator) -> list[CatalogUpdate]:
    """Fill empty and stale machine entries of each target language with ``translator``."""
    updates: list[CatalogUpdate] = []
    for lang in check_targets(video, langs):
        catalog, path, todo = pending(video, lang)
        outputs = translator.translate([s.text for s in todo], source=video.lang, target=lang) if todo else []
        sources = {s.id: s for s in todo}
        updates.append(_write(catalog, path, sources, dict(zip(sources, outputs, strict=True))))
    return updates
