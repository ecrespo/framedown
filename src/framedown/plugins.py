"""Plugin discovery through entry points (REQ-LAY-005, technical design §3.7)."""

import logging
from functools import cache
from importlib.metadata import EntryPoint, entry_points
from typing import Any

from framedown.spec.errors import FormatError
from framedown.spec.models import Diagnostic

log = logging.getLogger(__name__)

GROUPS = (
    "framedown.layouts",
    "framedown.themes",
    "framedown.tts",
    "framedown.translators",
    "framedown.adapters",
)


def _is_builtin(ep: EntryPoint) -> bool:
    return ep.value.startswith("framedown.")


@cache
def _registry(group: str) -> dict[str, EntryPoint]:
    found: dict[str, EntryPoint] = {}
    eps = sorted(entry_points(group=group), key=lambda ep: (not _is_builtin(ep), ep.name))
    for ep in eps:
        if ep.name in found:
            log.warning("plugin %r in %s is shadowed by %s", ep.name, group, found[ep.name].value)
            continue
        found[ep.name] = ep
    return found


@cache
def _instance(group: str, name: str) -> Any:
    obj = _registry(group)[name].load()
    return obj() if isinstance(obj, type) else obj


def clear_cache() -> None:
    _registry.cache_clear()
    _instance.cache_clear()


def available(group: str) -> list[str]:
    return sorted(_registry(group))


def get(group: str, name: str, *, code: str, label: str) -> Any:
    if name not in _registry(group):
        names = ", ".join(available(group)) or "none"
        raise FormatError(
            [Diagnostic(code=code, severity="error", message=f"unknown {label} {name!r}; available: {names}")]
        )
    return _instance(group, name)


def get_theme(name: str) -> Any:
    return get("framedown.themes", name, code="FD-E010", label="theme")


def get_layout(name: str) -> Any:
    return get("framedown.layouts", name, code="FD-E011", label="layout")
