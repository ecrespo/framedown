"""Theme protocol and font descriptor."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class FontFile:
    family: str
    weight: int
    style: str
    path: Path
    license: str  # license file name, next to the font file

    @property
    def mime(self) -> str:
        return {".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".otf": "font/otf"}[
            self.path.suffix
        ]


@runtime_checkable
class Theme(Protocol):
    name: str
    description: str

    def css(self) -> str: ...

    def fonts(self) -> list[FontFile]: ...

    def code_style(self) -> dict[str, str]: ...
