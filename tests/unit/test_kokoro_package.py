"""T-310 — the separate `framedown-kokoro` package (REQ-AUD-008, REQ-AUD-001)."""

import importlib.util
import io
import sys
import tomllib
import wave
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import numpy as np
import pytest

from framedown.tts import TTSEngine

ROOT = Path(__file__).parents[2]
PLUGIN = ROOT / "plugins" / "framedown-kokoro"


def _module() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "framedown_kokoro", PLUGIN / "src" / "framedown_kokoro" / "__init__.py"
    )
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["framedown_kokoro"] = module
    spec.loader.exec_module(module)
    return module


@pytest.mark.req("REQ-AUD-008")
def test_package_metadata() -> None:
    meta = tomllib.loads((PLUGIN / "pyproject.toml").read_text())
    project = meta["project"]
    assert project["name"] == "framedown-kokoro"
    assert project["license"] == "Apache-2.0"
    deps = " ".join(project["dependencies"])
    assert "kokoro" in deps
    assert "framedown" in deps
    assert project["entry-points"]["framedown.tts"] == {"kokoro": "framedown_kokoro:KokoroEngine"}
    notice = (PLUGIN / "NOTICE").read_text()
    assert "GPL" in notice
    assert "espeak-ng" in notice
    assert "NVIDIA" in notice


@pytest.mark.req("REQ-AUD-008")
def test_framedown_does_not_depend_on_it() -> None:
    root = tomllib.loads((ROOT / "pyproject.toml").read_text())
    text = str(root["project"]) + str(root.get("tool", {}).get("uv", {}))
    assert "kokoro" not in text
    assert "plugins" in str(root["tool"]["hatch"]["build"]["targets"]["sdist"]["exclude"])


class _FakePipeline:
    def __init__(self, lang_code: str) -> None:
        self.lang_code = lang_code

    def __call__(self, text: str, voice: str, speed: float = 1.0) -> Any:
        words = text.split()
        audio = np.sin(np.linspace(0, 200, 24_000)).astype(np.float32)  # 1 s at 24 kHz
        tokens = [
            SimpleNamespace(text=w, start_ts=i * 0.3, end_ts=i * 0.3 + 0.25, whitespace=" ")
            for i, w in enumerate(words)
        ]
        yield SimpleNamespace(graphemes=text, audio=audio, tokens=tokens)
        yield SimpleNamespace(graphemes=text, audio=audio, tokens=None)  # second chunk, no timings


@pytest.mark.req("REQ-AUD-001")
def test_adapter_resamples_and_maps_timings() -> None:
    module = _module()
    engine = module.KokoroEngine(pipeline_factory=_FakePipeline)
    assert isinstance(engine, TTSEngine)
    assert (engine.name, engine.cloud, engine.priority) == ("kokoro", False, 100)
    assert {v["lang"] for v in engine.voices()} >= {"en", "es"}
    assert all(v["lang"] == "es" for v in engine.voices("es"))
    speech = engine.synthesize("Hola a todos", voice=None, lang="es")
    with wave.open(io.BytesIO(speech.wav)) as wav:
        assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (48_000, 1, 2)
        assert wav.getnframes() == 96_000
    assert speech.duration == pytest.approx(2.0)
    assert speech.words is None  # one chunk had no timings → let framedown align


def test_unknown_language_is_a_dependency_error() -> None:
    from framedown.spec import DependencyError

    module = _module()
    with pytest.raises(DependencyError):
        module.KokoroEngine(pipeline_factory=_FakePipeline).synthesize("x", voice=None, lang="de")
