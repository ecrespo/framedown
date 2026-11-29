"""T-403 — translate fills empty and stale machine entries only (REQ-I18N-002)."""

from pathlib import Path

import pytest
import yaml

import framedown
from framedown.i18n import load_catalog, short_hash
from framedown.i18n.translate import apply_texts, translate_video

DOC = "---\nlang: es\nlanguages: [es, en]\n---\n# Hola\nUn mundo.\n\n> [!SAY] Buenos días.\n"


class Upper:
    name = "upper"
    cloud = False

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def translate(self, texts: list[str], *, source: str, target: str) -> list[str]:
        self.calls.append(texts)
        return [t.upper() for t in texts]


def _load(tmp_path: Path, text: str = DOC) -> framedown.Video:
    (tmp_path / "video.md").write_text(text, encoding="utf-8")
    return framedown.load(tmp_path / "video.md")


def _entries(tmp_path: Path) -> dict[str, dict[str, object]]:
    return yaml.safe_load((tmp_path / "i18n" / "en.yaml").read_text(encoding="utf-8"))["entries"]


@pytest.mark.req("REQ-I18N-002")
def test_fills_empty_entries_as_machine(tmp_path: Path) -> None:
    translator = Upper()
    [update] = translate_video(_load(tmp_path), ["en"], translator)
    assert (update.lang, update.filled, update.kept_human) == ("en", 3, 0)
    entries = _entries(tmp_path)
    assert entries["s1-e1"]["text"] == "HOLA"
    assert entries["s1-e1"]["origin"] == "machine"
    assert entries["s1-e1"]["machine_hash"] == short_hash("HOLA")
    assert entries["s1-say"]["text"] == "BUENOS DÍAS."
    again = Upper()
    [second] = translate_video(_load(tmp_path), ["en"], again)
    assert again.calls == []
    assert second.filled == 0


@pytest.mark.req("REQ-I18N-002")
def test_human_and_edited_entries_are_never_touched(tmp_path: Path) -> None:
    translate_video(_load(tmp_path), ["en"], Upper())
    path = tmp_path / "i18n" / "en.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["entries"]["s1-e1"]["text"] = "Hello"  # edited by hand, origin left as machine
    data["entries"]["s1-e2"]["origin"] = "human"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    changed = (
        DOC.replace("# Hola", "# Hola otra vez")
        .replace("Un mundo.", "Un mundo nuevo.")
        .replace("Buenos días.", "Buenas noches.")
    )
    translator = Upper()
    [update] = translate_video(_load(tmp_path, changed), ["en"], translator)
    assert translator.calls == [["Buenas noches."]]
    assert (update.filled, update.kept_human) == (1, 2)
    entries = _entries(tmp_path)
    assert entries["s1-e1"]["text"] == "Hello"
    assert entries["s1-e2"]["text"] == "UN MUNDO."
    assert entries["s1-say"]["text"] == "BUENAS NOCHES."
    assert entries["s1-say"]["source"] == "Buenas noches."


@pytest.mark.req("REQ-I18N-002")
def test_apply_texts_reports_unknown_ids(tmp_path: Path) -> None:
    video = _load(tmp_path)
    result = apply_texts(video, "en", {"s1-e1": "Hello", "nope": "x"})
    assert (result.filled, result.unknown) == (1, ["nope"])
    catalog = load_catalog(result.path, lang="en", source_lang="es")
    assert catalog.entries["s1-e1"].text == "Hello"
    assert catalog.entries["s1-e2"].text == ""


def test_target_must_be_an_output_language(tmp_path: Path) -> None:
    with pytest.raises(framedown.FormatError):
        translate_video(_load(tmp_path), ["fr"], Upper())
    with pytest.raises(framedown.FormatError):
        translate_video(_load(tmp_path), ["es"], Upper())
