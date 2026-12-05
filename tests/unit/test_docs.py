"""T-609 — plugin guide and skill references cover what is installed (REQ-LAY-005, REQ-SKL-002)."""

import re
import tomllib
from pathlib import Path

import pytest

import framedown
from framedown.plugins import available

ROOT = Path(__file__).parents[2]
GUIDE = ROOT / "docs" / "plugins.md"
LAYOUTS = ROOT / "src" / "framedown" / "skills" / "framedown" / "references" / "layouts.md"
FORMAT = ROOT / "src" / "framedown" / "skills" / "framedown" / "references" / "format.md"


@pytest.mark.req("REQ-LAY-005")
def test_guide_covers_every_plugin_group() -> None:
    text = GUIDE.read_text(encoding="utf-8")
    groups = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["entry-points"]
    for group in groups:
        assert f'"{group}"' in text or f"`{group}`" in text, group
    for name in ("Layout", "Theme", "TTSEngine", "Translator", "Adapter", "AnimationSpec"):
        assert name in text


@pytest.mark.req("REQ-LAY-005")
def test_guide_example_layout_works(tmp_path: Path) -> None:
    text = GUIDE.read_text(encoding="utf-8")
    code = re.search(r"```python\n(# layout example\n.*?)```", text, re.S)
    assert code, "the guide needs a runnable layout example"
    namespace: dict[str, object] = {}
    exec(compile(code[1], "plugins.md", "exec"), namespace)  # noqa: S102 - our own documentation
    layout = namespace["CalloutLayout"]()  # type: ignore[operator]
    from framedown.layouts.base import render_scene
    from framedown.plugins import get_theme

    video = framedown.loads("<!-- layout: title -->\n# Hello\nWorld\n")
    from unittest import mock

    with mock.patch("framedown.plugins.get_layout", return_value=layout):
        html = render_scene(video.scenes[0], video, get_theme("midnight"), asset=lambda s: s)
    assert "fd-callout" in html
    assert "Hello" in html


@pytest.mark.req("REQ-SKL-002")
def test_skill_lists_every_builtin_layout_and_phase6_syntax() -> None:
    layouts = LAYOUTS.read_text(encoding="utf-8")
    for name in available("framedown.layouts"):
        assert f"`{name}`" in layouts, name
    fmt = FORMAT.read_text(encoding="utf-8")
    for token in ('{steps="', "```mermaid", "kenburns", "{start=", "muted", "import marp"):
        assert token in fmt + layouts, token


@pytest.mark.req("REQ-CAP-005", "REQ-CHK-006")
def test_docs_and_skills_document_caption_band_and_fd_w107() -> None:
    assert "--fd-caption-band" in GUIDE.read_text(encoding="utf-8")
    guide = (ROOT / "docs" / "guide.md").read_text(encoding="utf-8")
    assert "FD-W107" in guide
    refs = ROOT / "src" / "framedown" / "skills" / "framedown" / "references"
    assert "FD-W107" in (refs / "review.md").read_text(encoding="utf-8")
    assert "caption band" in (refs / "voice.md").read_text(encoding="utf-8").lower()
    assert "--fd-caption-band" in (refs / "layouts.md").read_text(encoding="utf-8")
