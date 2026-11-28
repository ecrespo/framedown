"""`framedown.toml` project configuration (data model §3.1)."""

import tomllib
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from framedown.spec.errors import FormatError
from framedown.spec.models import Diagnostic

CONFIG_NAME = "framedown.toml"


class _Section(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)


class Project(_Section):
    root: str = "."


class RenderSettings(_Section):
    workers: int = Field(1, ge=1, le=64)
    quality: Literal["draft", "final"] = "final"


class Limits(_Section):
    max_duration: float = Field(1800, gt=0)
    max_width: int = Field(3840, ge=16)
    max_height: int = Field(3840, ge=16)


class SecuritySettings(_Section):
    allow_cloud: bool = False
    allow_scripts: bool = False


class TTSSettings(_Section):
    engine: str = "auto"


class TranslateSettings(_Section):
    engine: str = "command"
    command: list[str] = Field(default_factory=list)


class Config(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    project: Project = Project()
    render: RenderSettings = RenderSettings()
    limits: Limits = Limits()
    security: SecuritySettings = SecuritySettings()
    tts: TTSSettings = TTSSettings()
    translate: TranslateSettings = TranslateSettings()
    path: Path | None = None
    root: Path = Path(".")
    warnings: list[Diagnostic] = Field(default_factory=list)


_SECTIONS: dict[str, type[_Section]] = {
    "project": Project,
    "render": RenderSettings,
    "limits": Limits,
    "security": SecuritySettings,
    "tts": TTSSettings,
    "translate": TranslateSettings,
}


def find_config(start: Path) -> Path | None:
    for directory in [start.resolve(), *start.resolve().parents]:
        candidate = directory / CONFIG_NAME
        if candidate.is_file():
            return candidate
    return None


def _unknown_keys(data: dict[str, Any], file: str) -> list[Diagnostic]:
    found: list[Diagnostic] = []
    for section, values in data.items():
        if section not in _SECTIONS:
            found.append(
                Diagnostic(
                    code="FD-W100", severity="warning", message=f"unknown section [{section}]", file=file
                )
            )
            continue
        if isinstance(values, dict):
            for key in set(values) - set(_SECTIONS[section].model_fields):
                found.append(
                    Diagnostic(
                        code="FD-W100", severity="warning", message=f"unknown key {section}.{key}", file=file
                    )
                )
    return found


def load_config(start: Path) -> Config:
    path = find_config(start)
    if path is None:
        return Config(root=start.resolve())
    file = str(path)
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as err:
        raise FormatError(
            [Diagnostic(code="FD-E013", severity="error", message=str(err), file=file)]
        ) from err
    try:
        config = Config.model_validate({k: v for k, v in data.items() if k in _SECTIONS})
    except ValidationError as err:
        diagnostics = [
            Diagnostic(
                code="FD-E013",
                severity="error",
                message=f"{'.'.join(map(str, e['loc']))}: {e['msg']}",
                file=file,
            )
            for e in err.errors()
        ]
        raise FormatError(diagnostics) from err
    root = (path.parent / config.project.root).resolve()
    return config.model_copy(update={"path": path, "root": root, "warnings": _unknown_keys(data, file)})
