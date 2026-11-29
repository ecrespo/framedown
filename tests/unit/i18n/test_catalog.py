"""T-401 — translation catalogs (REQ-I18N-001)."""

from pathlib import Path

import pytest
import yaml
from framedown.i18n import (
    Catalog,
    Entry,
    is_protected,
    merge,
    needs_text,
    short_hash,
    sync_catalog,
    translatable,
)

import framedown

DOC = """---
lang: es
languages: [es, en, fr]
---
## Rendimiento
# Markdown → vídeo
Un párrafo con **negrita**.

> [!SAY] Hola a todos.

> [!SAY:fr] Bonjour à tous.
---
# Lista
- Primero
- Segundo
---
# Datos
| Año | Valor |
| --- | --- |
| Uno | 12 |
| Dos | 3,5 |
"""


def _video(tmp_path: Path) -> framedown.Video:
    path = tmp_path / "video.md"
    path.write_text(DOC, encoding="utf-8")
    return framedown.load(path)


@pytest.mark.req("REQ-I18N-001")
def test_translatable_ids(tmp_path: Path) -> None:
    sources = {s.id: (s.kind, s.text) for s in translatable(_video(tmp_path), "en")}
    assert sources["s1-say"] == ("narration", "Hola a todos.")
    assert sources["s1-e2"] == ("text", "Markdown → vídeo")
    assert sources["s1-e3"] == ("text", "Un párrafo con negrita.")
    assert sources["s2-e2-i1"][1] == "Primero" or any(t == "Primero" for _, t in sources.values())
    texts = {t for _, t in sources.values()}
    assert {"Año", "Valor", "Uno", "Dos"} <= texts
    assert "12" not in texts
    assert "3,5" not in texts
    # inline [!SAY:fr] wins: no narration entry for French
    assert "s1-say" not in {s.id for s in translatable(_video(tmp_path), "fr")}


@pytest.mark.req("REQ-I18N-001")
def test_sync_writes_empty_entries(tmp_path: Path) -> None:
    video = _video(tmp_path)
    catalog, path = sync_catalog(video, "en")
    assert path == tmp_path / "i18n" / "en.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert (data["lang"], data["source_lang"]) == ("en", "es")
    entry = data["entries"]["s1-e2"]
    assert entry == {
        "kind": "text",
        "source": "Markdown → vídeo",
        "source_hash": short_hash("Markdown → vídeo"),
        "text": "",
        "origin": "machine",
        "machine_hash": None,
    }
    assert path.read_text(encoding="utf-8").startswith("# framedown translation catalog")
    again, _ = sync_catalog(video, "en")
    assert again == catalog


@pytest.mark.req("REQ-I18N-001")
def test_merge_keeps_removed_ids_as_stale() -> None:
    old = Catalog(
        lang="en",
        source_lang="es",
        entries={"gone": Entry(kind="text", source="x", source_hash=short_hash("x"), text="X")},
    )
    merged = merge(old, [])
    assert merged.entries == {}
    assert merged.stale["gone"].text == "X"


def test_protection_rules() -> None:
    machine = Entry(
        kind="text", source="a", source_hash=short_hash("a"), text="A", machine_hash=short_hash("A")
    )
    edited = machine.model_copy(update={"text": "A!"})
    human = machine.model_copy(update={"origin": "human"})
    assert not is_protected(machine)
    assert is_protected(edited)
    assert is_protected(human)
    assert not needs_text(machine, short_hash("a"))
    assert needs_text(machine, short_hash("changed"))
    assert not needs_text(edited, short_hash("changed"))
    assert needs_text(Entry(kind="text", source="a", source_hash=short_hash("a")), short_hash("a"))
