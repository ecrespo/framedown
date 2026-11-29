"""T-404 — rendering a language uses its catalog (REQ-I18N-003)."""

from pathlib import Path

import pytest
from framedown.i18n.apply import localize
from tests.helpers.browser import compile_text  # noqa: F401  (keeps helper import style)

import framedown
from framedown.audio.narration import voice_for
from framedown.i18n import load_catalog
from framedown.i18n.translate import apply_texts

DOC = """---
lang: es
languages: [es, en]
voice: es-voz
voices: {en: en-voice}
---
# Hola *mundo*
- Uno
- Dos

> [!SAY] Buenos días.
---
# Datos
| Año | Valor |
| --- | --- |
| Uno | 12 |
"""


def _video(tmp_path: Path) -> framedown.Video:
    (tmp_path / "video.md").write_text(DOC, encoding="utf-8")
    return framedown.load(tmp_path / "video.md")


@pytest.mark.req("REQ-I18N-003")
def test_texts_narration_and_voice(tmp_path: Path) -> None:
    video = _video(tmp_path)
    apply_texts(video, "en", {"s1-e1": "Hello *world*", "s1-say": "Good morning.", "s2-e2-h1": "Year"})
    local, diagnostics = localize(video, "en")
    headline = local.scenes[0].elements[0]
    assert headline.text == "Hello world"
    assert headline.html == "Hello <em>world</em>"
    assert local.scenes[0].narration["en"].text == "Good morning."
    assert local.scenes[0].narration["es"].text == "Buenos días."
    assert local.scenes[1].elements[1].table is not None
    assert local.scenes[1].elements[1].table.header == ["Year", "Valor"]
    assert voice_for(local, "en") == "en-voice"
    assert video.scenes[0].elements[0].text == "Hola mundo"  # the original is untouched
    missing = {d.message.split()[3] for d in diagnostics}
    assert {d.code for d in diagnostics} == {"FD-W401"}
    assert {"s1-e2-i1", "s1-e2-i2", "s2-e2-h2", "s2-e2-r1c1"} <= missing or len(diagnostics) == 5
    items = [i.text for i in local.scenes[0].elements[1].items]
    assert items == ["Uno", "Dos"]  # empty entries fall back to the source text


@pytest.mark.req("REQ-I18N-003")
def test_rendering_a_language_writes_missing_entries(tmp_path: Path) -> None:
    video = _video(tmp_path)
    localize(video, "en")
    catalog = load_catalog(tmp_path / "i18n" / "en.yaml", lang="en", source_lang="es")
    assert catalog.entries["s1-e1"].text == ""


def test_source_language_is_unchanged(tmp_path: Path) -> None:
    video = _video(tmp_path)
    assert localize(video, "es") == (video, [])
    assert not (tmp_path / "i18n").exists()
