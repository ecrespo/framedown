"""Progress events (REQ-RND-007)."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class ProgressEvent:
    stage: str  # audio | compile | capture | encode | done
    frame: int
    frames: int
    message: str = ""

    @property
    def fraction(self) -> float:
        return self.frame / self.frames if self.frames else 1.0


ProgressCallback = Callable[[ProgressEvent], None]


def progress_step(frames: int) -> int:
    """Emit at least every 5 % of the frames."""
    return max(1, frames // 20)
