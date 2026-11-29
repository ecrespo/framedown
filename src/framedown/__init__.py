"""framedown — write Markdown, render video."""

from importlib.metadata import PackageNotFoundError, version

from framedown.api import (
    RenderResult,
    check,
    export,
    init,
    load,
    loads,
    plan,
    plan_json,
    render,
    snapshot,
    tts_preview,
    validate,
)
from framedown.spec import (
    DependencyError,
    Diagnostic,
    FormatError,
    FramedownError,
    RenderCancelled,
    RenderError,
    SecurityError,
    Timeline,
    Video,
)

try:
    __version__ = version("framedown")
except PackageNotFoundError:  # pragma: no cover - only when running from a raw checkout
    __version__ = "0.0.0"

__all__ = [
    "DependencyError",
    "Diagnostic",
    "FormatError",
    "FramedownError",
    "RenderCancelled",
    "RenderError",
    "RenderResult",
    "SecurityError",
    "Timeline",
    "Video",
    "__version__",
    "check",
    "export",
    "init",
    "load",
    "loads",
    "plan",
    "plan_json",
    "render",
    "snapshot",
    "tts_preview",
    "validate",
]
