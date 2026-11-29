"""Engine selection: explicit name, or `auto` = highest-priority installed engine (REQ-AUD-003)."""

from typing import cast

from framedown.plugins import _registry, available, get
from framedown.spec.errors import DependencyError, SecurityError
from framedown.tts.base import TTSEngine

GROUP = "framedown.tts"
BUILTIN_FALLBACK = "tone"
INSTALL_HINT = "install a TTS engine (pip install framedown-kokoro) or render with --tts tone"


def get_engine(name: str) -> TTSEngine:
    if name not in _registry(GROUP):
        names = ", ".join(available(GROUP)) or "none"
        raise DependencyError(f"TTS engine {name!r} is not installed (installed: {names}); {INSTALL_HINT}")
    return cast("TTSEngine", get(GROUP, name, code="FD-E600", label="TTS engine"))


def _guard(engine: TTSEngine, allow_cloud: bool) -> TTSEngine:
    if engine.cloud and not allow_cloud:
        raise SecurityError(
            f"TTS engine {engine.name!r} sends text to a cloud service; enable it with "
            "`allow_cloud = true` under [security] in framedown.toml or --allow-cloud",
            code="FD-E502",
        )
    return engine


def select_engine(name: str = "auto", *, allow_cloud: bool = False) -> TTSEngine:
    if name != "auto":
        return _guard(get_engine(name), allow_cloud)
    candidates = [get_engine(n) for n in available(GROUP) if n != BUILTIN_FALLBACK]
    candidates = [e for e in candidates if allow_cloud or not e.cloud]
    if not candidates:
        raise DependencyError(f"narration needs a TTS engine and none is installed; {INSTALL_HINT}")
    return max(candidates, key=lambda e: (getattr(e, "priority", 0), e.name))
