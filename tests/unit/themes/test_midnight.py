"""T-110 — the bundled `midnight` theme (REQ-LAY-003, REQ-LAY-006)."""

from pathlib import Path

import pytest

from framedown.plugins import get_theme

ROOT = Path(__file__).parents[3]
TOKENS = ("--fd-bg", "--fd-fg", "--fd-muted", "--fd-accent", "--fd-font", "--fd-code-font", "--fd-code-bg")


@pytest.mark.req("REQ-LAY-003")
def test_midnight_defines_css_tokens() -> None:
    css = get_theme("midnight").css()
    for token in TOKENS:
        assert f"{token}:" in css


@pytest.mark.req("REQ-LAY-006")
def test_midnight_fonts_are_bundled_ofl_and_in_notice() -> None:
    theme = get_theme("midnight")
    fonts = theme.fonts()
    assert {f.family for f in fonts} == {"Inter", "Fira Code"}
    notice = (ROOT / "NOTICE").read_text()
    for font in fonts:
        assert font.path.is_file()
        assert font.path.suffix == ".woff2"
        assert font.path.stat().st_size < 200_000
        license_file = font.path.parent / font.license
        assert "SIL Open Font License" in license_file.read_text()
        assert font.path.name in notice


@pytest.mark.req("REQ-LAY-009")
def test_midnight_code_style_covers_common_tokens() -> None:
    style = get_theme("midnight").code_style()
    for token in ("Keyword", "String", "Comment", "Name.Function", "Number", "Operator"):
        assert style[token].startswith("#")
