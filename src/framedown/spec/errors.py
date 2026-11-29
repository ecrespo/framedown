"""Exception hierarchy; the CLI maps each class to an exit code (API §B)."""

from framedown.spec.models import Diagnostic


class FramedownError(Exception):
    """Base class for framedown errors."""

    exit_code = 1
    code = "FD-E013"

    @property
    def text(self) -> str:
        """``FD-Exxx: message`` (MCP tool errors, ``RenderJob.error``)."""
        message = str(self)
        return message if message.startswith("FD-") else f"{self.code}: {message}"


class FormatError(FramedownError):
    """The input is invalid; carries every diagnostic (REQ-FMT-017)."""

    exit_code = 1

    def __init__(self, diagnostics: list[Diagnostic]) -> None:
        self.diagnostics = diagnostics
        super().__init__("\n".join(str(d) for d in diagnostics))

    @property
    def code(self) -> str:  # type: ignore[override]
        errors = [d for d in self.diagnostics if d.severity == "error"] or self.diagnostics
        return errors[0].code if errors else "FD-E013"

    @property
    def text(self) -> str:
        parts = []
        for d in self.diagnostics:
            where = f" ({d.file or '<string>'}:{d.line})" if d.line else ""
            parts.append(f"{d.code}: {d.message}{where}")
        return "\n".join(parts) or self.code


class DependencyError(FramedownError):
    """A required external program or extra is missing."""

    exit_code = 3
    code = "FD-E600"


class RenderError(FramedownError):
    """Rendering or encoding failed."""

    exit_code = 4
    code = "FD-E601"


class RenderCancelled(FramedownError):
    """The render was cancelled by the caller."""

    exit_code = 130
    code = "FD-E602"


class TranslationError(FramedownError):
    """A translator failed (FD-E402)."""

    exit_code = 4
    code = "FD-E402"


class SecurityError(FramedownError):
    """A path or limit violated the security policy."""

    exit_code = 5

    def __init__(self, message: str, code: str = "FD-E500") -> None:
        self.code = code
        super().__init__(f"{code}: {message}")
