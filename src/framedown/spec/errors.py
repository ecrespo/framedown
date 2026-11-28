"""Exception hierarchy; the CLI maps each class to an exit code (API §B)."""

from framedown.spec.models import Diagnostic


class FramedownError(Exception):
    """Base class for framedown errors."""

    exit_code = 1


class FormatError(FramedownError):
    """The input is invalid; carries every diagnostic (REQ-FMT-017)."""

    exit_code = 1

    def __init__(self, diagnostics: list[Diagnostic]) -> None:
        self.diagnostics = diagnostics
        super().__init__("\n".join(str(d) for d in diagnostics))


class DependencyError(FramedownError):
    """A required external program or extra is missing."""

    exit_code = 3


class RenderError(FramedownError):
    """Rendering or encoding failed."""

    exit_code = 4


class RenderCancelled(FramedownError):  # noqa: N818 - public API name from the spec
    """The render was cancelled by the caller."""

    exit_code = 130


class SecurityError(FramedownError):
    """A path or limit violated the security policy."""

    exit_code = 5

    def __init__(self, message: str, code: str = "FD-E500") -> None:
        self.code = code
        super().__init__(f"{code}: {message}")
