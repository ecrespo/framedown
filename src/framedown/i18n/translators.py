"""Translator plugins (`framedown.translators`, API §D.5) and the built-in `command` translator."""

import json
import subprocess
from typing import Protocol, cast, runtime_checkable

from framedown.config import Config
from framedown.plugins import _registry, available, get
from framedown.spec.errors import DependencyError, SecurityError, TranslationError

GROUP = "framedown.translators"
TIMEOUT = 300.0


@runtime_checkable
class Translator(Protocol):
    name: str
    cloud: bool

    def translate(self, texts: list[str], *, source: str, target: str) -> list[str]: ...


class CommandTranslator:
    """Runs ``[translate] command`` (an argv, never a shell) with JSON on stdin and stdout."""

    name = "command"
    cloud = False

    def __init__(self, command: list[str] | None = None, *, timeout: float = TIMEOUT) -> None:
        self.command = list(command or [])
        self.timeout = timeout

    def translate(self, texts: list[str], *, source: str, target: str) -> list[str]:
        if not texts:
            return []
        if not self.command:
            raise DependencyError("the command translator needs `[translate] command` in framedown.toml")
        request = json.dumps({"source": source, "target": target, "texts": texts}, ensure_ascii=False)
        try:
            proc = subprocess.run(
                self.command, input=request, capture_output=True, text=True, timeout=self.timeout, check=False
            )
        except FileNotFoundError as exc:
            raise DependencyError(f"translator command not found: {self.command[0]}") from exc
        except subprocess.TimeoutExpired as exc:
            raise TranslationError(f"translator timed out after {self.timeout:g}s") from exc
        if proc.returncode != 0:
            tail = "\n".join(proc.stderr.strip().splitlines()[-10:])
            raise TranslationError(f"translator exited with status {proc.returncode}: {tail}")
        try:
            out = json.loads(proc.stdout)["texts"]
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            raise TranslationError('translator must print {"texts": [...]} as JSON') from exc
        if not isinstance(out, list) or len(out) != len(texts) or not all(isinstance(t, str) for t in out):
            raise TranslationError(
                f"translator returned {len(out) if isinstance(out, list) else 'no'} texts for {len(texts)}"
            )
        return [str(t) for t in out]


def select_translator(name: str | None, config: Config, *, allow_cloud: bool = False) -> Translator:
    """``name`` (default ``[translate] engine``); cloud translators need ``allow_cloud``."""
    engine = name or config.translate.engine
    if engine == "command":
        if not config.translate.command:
            raise DependencyError("the command translator needs `[translate] command` in framedown.toml")
        return CommandTranslator(config.translate.command)
    if engine not in _registry(GROUP):
        names = ", ".join(available(GROUP)) or "none"
        raise DependencyError(f"translator {engine!r} is not installed (installed: {names})")
    translator = cast("Translator", get(GROUP, engine, code="FD-E600", label="translator"))
    if translator.cloud and not (allow_cloud or config.security.allow_cloud):
        raise SecurityError(
            f"translator {engine!r} sends text to a cloud service; enable it with `allow_cloud = true` "
            "under [security] in framedown.toml or --allow-cloud",
            code="FD-E502",
        )
    return translator
