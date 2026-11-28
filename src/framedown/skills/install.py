"""Install the bundled agent skill (REQ-SKL-003)."""

import shutil
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path

from framedown.spec.errors import FormatError
from framedown.spec.models import Diagnostic


def skill_source() -> Path:
    return Path(str(files("framedown.skills") / "framedown"))


def default_destination() -> Path:
    return Path.home() / ".claude" / "skills" / "framedown"


def _tree(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


@dataclass(frozen=True)
class InstallResult:
    path: Path
    changed: bool


def install_skill(dest: Path | None = None, *, force: bool = False) -> InstallResult:
    """Copy the skill; an identical copy is left alone, a modified one needs ``force``."""
    target = dest or default_destination()
    source = _tree(skill_source())
    if target.exists():
        current = _tree(target)
        if current == source:
            return InstallResult(target, changed=False)
        if not force:
            raise FormatError(
                [
                    Diagnostic(
                        code="FD-E013",
                        severity="error",
                        message=f"{target} differs from the bundled skill (edited?); use --force to overwrite",
                    )
                ]
            )
        shutil.rmtree(target)
    for relative, data in source.items():
        path = target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return InstallResult(target, changed=True)
