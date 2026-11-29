"""Security policy: root confinement (REQ-SEC-001) and render limits (REQ-SEC-002)."""

from pathlib import Path
from typing import TYPE_CHECKING

from framedown.spec.errors import SecurityError
from framedown.spec.models import Timeline

if TYPE_CHECKING:
    from framedown.config import Config


def confine(ref: str | Path, root: Path, *, base: Path | None = None) -> Path:
    """Resolve ``ref`` (relative to ``base``) and require it to stay inside ``root``."""
    root = root.resolve()
    candidate = Path(ref)
    if not candidate.is_absolute():
        candidate = (base or root) / candidate
    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(root):
        raise SecurityError(f"path {str(ref)!r} resolves outside the project root {root}")
    return resolved


def check_limits(timeline: Timeline, config: Config) -> None:
    limits = config.limits
    if timeline.duration > limits.max_duration:
        raise SecurityError(
            f"duration {timeline.duration:g}s exceeds limits.max_duration={limits.max_duration:g}s",
            code="FD-E501",
        )
    if timeline.width > limits.max_width or timeline.height > limits.max_height:
        raise SecurityError(
            f"resolution {timeline.width}x{timeline.height} exceeds {limits.max_width}x{limits.max_height}",
            code="FD-E501",
        )
