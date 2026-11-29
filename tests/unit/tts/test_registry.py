"""T-302 — TTS protocol, `auto` selection and cloud guard (REQ-AUD-001, REQ-AUD-003, REQ-SEC-003)."""

from collections.abc import Iterator
from importlib.metadata import EntryPoint

import pytest

from framedown import plugins
from framedown.spec import DependencyError, SecurityError
from framedown.tts import Speech, TTSEngine, select_engine


class LocalEngine:
    name = "local"
    version = "1"
    cloud = False
    priority = 50

    def voices(self, lang: str | None = None) -> list[dict[str, str]]:
        return [{"id": "v1", "lang": "en"}]

    def synthesize(self, text: str, *, voice: str | None, lang: str) -> Speech:
        return Speech(wav=b"", duration=0.0, words=None)


class BetterEngine(LocalEngine):
    name = "better"
    priority = 100


class CloudEngine(LocalEngine):
    name = "cloudy"
    cloud = True
    priority = 1000


def _install(monkeypatch: pytest.MonkeyPatch, *names: str) -> None:
    eps = [
        EntryPoint(name=n, value=f"tests.unit.tts.test_registry:{cls}", group="framedown.tts")
        for n, cls in names
    ]
    real = plugins.entry_points

    def fake(*, group: str) -> list[EntryPoint]:
        found = list(real(group=group))
        return [*found, *eps] if group == "framedown.tts" else found

    monkeypatch.setattr(plugins, "entry_points", fake)
    plugins.clear_cache()


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    plugins.clear_cache()
    yield
    plugins.clear_cache()


@pytest.mark.req("REQ-AUD-001")
def test_engines_load_from_entry_points(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch, ("local", "LocalEngine"))
    engine = select_engine("local")
    assert isinstance(engine, TTSEngine)
    assert engine.name == "local"
    assert "tone" in plugins.available("framedown.tts")


@pytest.mark.req("REQ-AUD-003")
def test_auto_picks_highest_priority_non_tone(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch, ("local", "LocalEngine"), ("better", "BetterEngine"))
    assert select_engine("auto").name == "better"


@pytest.mark.req("REQ-AUD-003")
def test_auto_without_engines_is_a_dependency_error() -> None:
    with pytest.raises(DependencyError) as info:
        select_engine("auto")
    assert info.value.exit_code == 3
    assert "pip install framedown-kokoro" in str(info.value)
    assert "--tts tone" in str(info.value)


def test_unknown_engine() -> None:
    with pytest.raises(DependencyError) as info:
        select_engine("piper")
    assert "piper" in str(info.value)


@pytest.mark.req("REQ-SEC-003")
def test_cloud_engines_need_opt_in(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch, ("cloudy", "CloudEngine"), ("local", "LocalEngine"))
    with pytest.raises(SecurityError) as info:
        select_engine("cloudy")
    assert info.value.code == "FD-E502"
    assert select_engine("cloudy", allow_cloud=True).name == "cloudy"
    assert select_engine("auto").name == "local"  # auto never picks a cloud engine without opt-in
    assert select_engine("auto", allow_cloud=True).name == "cloudy"
