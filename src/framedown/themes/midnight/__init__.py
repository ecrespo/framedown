"""The `midnight` theme: deep navy background, teal accent, Inter + Fira Code (OFL)."""

from importlib.resources import files
from pathlib import Path

from framedown.themes.base import FontFile

_HERE = Path(str(files(__name__)))
_FONTS = _HERE / "fonts"


class MidnightTheme:
    name = "midnight"
    description = "Deep navy background with a teal accent; Inter for text and Fira Code for code."

    def css(self) -> str:
        return (_HERE / "theme.css").read_text(encoding="utf-8")

    def fonts(self) -> list[FontFile]:
        return [
            FontFile("Inter", 400, "normal", _FONTS / "Inter-Regular.woff2", "OFL-Inter.txt"),
            FontFile("Inter", 600, "normal", _FONTS / "Inter-SemiBold.woff2", "OFL-Inter.txt"),
            FontFile("Inter", 800, "normal", _FONTS / "Inter-ExtraBold.woff2", "OFL-Inter.txt"),
            FontFile("Fira Code", 400, "normal", _FONTS / "FiraCode-Regular.woff2", "OFL-FiraCode.txt"),
        ]

    def code_style(self) -> dict[str, str]:
        return {
            "Text": "#dbe2f7",
            "Keyword": "#c4a7ff",
            "Keyword.Constant": "#f9a8d4",
            "Name.Function": "#7dd3fc",
            "Name.Class": "#fde68a",
            "Name.Builtin": "#5eead4",
            "Name.Tag": "#7dd3fc",
            "Name.Attribute": "#fde68a",
            "String": "#86efac",
            "Number": "#fdba74",
            "Operator": "#5eead4",
            "Punctuation": "#94a3c8",
            "Comment": "#64708f",
            "Generic.Heading": "#5eead4",
            "Generic.Subheading": "#c4a7ff",
            "Generic.Deleted": "#fca5a5",
            "Generic.Inserted": "#86efac",
        }
