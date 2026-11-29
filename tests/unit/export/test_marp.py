"""T-608 — `export --format marp` (REQ-EXP-004)."""

from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

import framedown
from framedown import cli
from framedown.importers.marp import marp_to_framedown

SOURCE = """---
title: Demo
size: 16:9
style:
  background: "#0b1020"
---
<!-- layout: title, class: lead, transition: slide 0.4, duration: 4 -->
# Hello {enter=blur}
One **idea** per scene.

> [!SAY] Welcome to the demo.

---
<!-- bg: #fff, color: #222 -->
## Steps
- Write
- Render

> [!SAY] Two steps only.
> [!SAY:es] Solo dos pasos.

---
```python
x = 1  # {not an attribute}
---
```
"""


def _export(tmp_path: Path) -> Path:
    src = tmp_path / "video.md"
    src.write_text(SOURCE, encoding="utf-8")
    return framedown.export(framedown.load(src), "marp", output=tmp_path / "deck")


@pytest.mark.req("REQ-EXP-004")
def test_one_slide_per_scene_with_notes(tmp_path: Path) -> None:
    deck = _export(tmp_path)
    assert deck == tmp_path / "deck" / "deck.md"
    text = deck.read_text(encoding="utf-8")
    front = yaml.safe_load(text.split("---\n")[1])
    assert front == {"marp": True, "title": "Demo", "size": "16:9", "backgroundColor": "#0b1020"}
    assert "<!-- _class: lead -->" in text
    assert "<!-- _transition: slide 0.4 -->" in text
    assert "<!-- _backgroundColor: #fff -->" in text
    assert "<!-- _color: #222 -->" in text
    assert "<!-- Welcome to the demo. -->" in text
    assert "<!-- Two steps only. -->" in text
    assert "Solo dos pasos" not in text
    assert "[!SAY" not in text
    assert "# Hello\n" in text
    assert "{enter=blur}" not in text
    assert "x = 1  # {not an attribute}\n---\n```" in text
    assert "layout:" not in text
    assert "duration:" not in text


@pytest.mark.req("REQ-EXP-004")
def test_round_trip_through_import(tmp_path: Path) -> None:
    deck = _export(tmp_path)
    back = framedown.loads(marp_to_framedown(deck.read_text(encoding="utf-8")))
    original = framedown.load(tmp_path / "video.md")
    assert len(back.scenes) == len(original.scenes) == 3
    assert [s.narration.get("en").text if s.narration.get("en") else None for s in back.scenes] == [
        "Welcome to the demo.",
        "Two steps only.",
        None,
    ]
    assert back.scenes[0].classes == ["lead"]


def test_cli_export_marp(tmp_path: Path) -> None:
    (tmp_path / "video.md").write_text(SOURCE, encoding="utf-8")
    result = CliRunner().invoke(
        cli.app, ["export", str(tmp_path / "video.md"), "--format", "marp", "-o", str(tmp_path / "m")]
    )
    assert result.exit_code == 0, result.output
    assert (tmp_path / "m" / "deck.md").is_file()


def test_notes_cannot_close_their_comment(tmp_path: Path) -> None:
    src = tmp_path / "v.md"
    src.write_text("# A\n\n> [!SAY] before --> <script>x</script>\n", encoding="utf-8")
    text = framedown.export(framedown.load(src), "marp", output=tmp_path / "d").read_text(encoding="utf-8")
    note = next(line for line in text.splitlines() if line.startswith("<!-- before"))
    assert note.count("-->") == 1
    assert note.endswith("-->")
