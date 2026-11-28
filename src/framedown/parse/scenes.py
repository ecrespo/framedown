"""Split a document body into scenes at `---` lines outside code fences (REQ-FMT-004)."""

import re
from dataclasses import dataclass

_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_SEPARATOR = re.compile(r"^---[ \t]*$")


@dataclass(frozen=True)
class RawScene:
    text: str
    line: int  # 1-based line of the scene's first line in the file

    @property
    def lines(self) -> list[str]:
        return self.text.split("\n")


def split_scenes(body: str, *, start_line: int) -> list[RawScene]:
    scenes: list[RawScene] = []
    current: list[str] = []
    current_start = start_line
    fence: str | None = None
    for offset, line in enumerate(body.split("\n")):
        match = _FENCE.match(line)
        if fence is None and match:
            fence = match[1]
        elif fence is not None and match and match[1][0] == fence[0] and len(match[1]) >= len(fence):
            if not line.strip()[len(match[1]) :].strip():
                fence = None
        elif fence is None and _SEPARATOR.match(line):
            scenes.append(RawScene("\n".join(current), current_start))
            current = []
            current_start = start_line + offset + 1
            continue
        current.append(line)
    scenes.append(RawScene("\n".join(current), current_start))
    return [s for s in scenes if s.text.strip()]
