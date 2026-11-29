"""framedown — write Markdown, render video."""

from importlib.metadata import PackageNotFoundError, version

from framedown.api import (
    RenderResult,
    check,
    export,
    import_marp,
    init,
    load,
    loads,
    plan,
    plan_json,
    render,
    snapshot,
    translate,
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
    TranslationError,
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
    "TranslationError",
    "Video",
    "__version__",
    "check",
    "export",
    "import_marp",
    "init",
    "load",
    "loads",
    "plan",
    "plan_json",
    "render",
    "snapshot",
    "translate",
    "tts_preview",
    "validate",
]
