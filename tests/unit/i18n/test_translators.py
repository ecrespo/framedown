"""T-402 — translator plugins and the `command` translator (REQ-I18N-006, REQ-SEC-003)."""

import sys
from pathlib import Path

import pytest
from framedown.i18n.translators import CommandTranslator, Translator, select_translator

from framedown.config import Config, SecuritySettings, TranslateSettings
from framedown.spec import DependencyError, SecurityError, TranslationError

SCRIPT = """
import json, sys
req = json.load(sys.stdin)
mode = sys.argv[1] if len(sys.argv) > 1 else "upper"
if mode == "fail":
    print("boom", file=sys.stderr); sys.exit(2)
if mode == "short":
    print(json.dumps({"texts": []})); sys.exit(0)
if mode == "garbage":
    print("not json"); sys.exit(0)
print(json.dumps({"texts": [f"[{req['source']}>{req['target']}] " + t.upper() for t in req["texts"]]}))
"""


@pytest.fixture
def script(tmp_path: Path) -> Path:
    path = tmp_path / "tr.py"
    path.write_text(SCRIPT, encoding="utf-8")
    return path


def _config(*command: str) -> Config:
    return Config(translate=TranslateSettings(engine="command", command=list(command)))


@pytest.mark.req("REQ-I18N-006")
def test_command_translator_round_trip(script: Path) -> None:
    translator = select_translator(None, _config(sys.executable, str(script)))
    assert isinstance(translator, Translator)
    assert translator.translate(["hola", "adiós"], source="es", target="en") == [
        "[es>en] HOLA",
        "[es>en] ADIÓS",
    ]
    assert translator.translate([], source="es", target="en") == []


@pytest.mark.req("REQ-I18N-006")
@pytest.mark.parametrize("mode", ["fail", "short", "garbage"])
def test_command_failures_are_e402(script: Path, mode: str) -> None:
    translator = CommandTranslator([sys.executable, str(script), mode])
    with pytest.raises(TranslationError) as info:
        translator.translate(["hola"], source="es", target="en")
    assert info.value.code == "FD-E402"
    assert info.value.exit_code == 4


def test_command_needs_configuration() -> None:
    with pytest.raises(DependencyError) as info:
        select_translator("command", Config())
    assert "[translate] command" in str(info.value)


def test_unknown_translator() -> None:
    with pytest.raises(DependencyError):
        select_translator("deepl", Config())


class CloudTranslator:
    name = "cloudy"
    cloud = True

    def translate(self, texts: list[str], *, source: str, target: str) -> list[str]:
        return texts


@pytest.mark.req("REQ-SEC-003")
def test_cloud_translator_needs_opt_in(monkeypatch: pytest.MonkeyPatch) -> None:
    from importlib.metadata import EntryPoint

    from framedown import plugins

    ep = EntryPoint(
        name="cloudy", value="tests.unit.i18n.test_translators:CloudTranslator", group="framedown.translators"
    )
    real = plugins.entry_points
    monkeypatch.setattr(
        plugins,
        "entry_points",
        lambda *, group: (
            [*real(group=group), ep] if group == "framedown.translators" else list(real(group=group))
        ),
    )
    plugins.clear_cache()
    try:
        with pytest.raises(SecurityError) as info:
            select_translator("cloudy", Config())
        assert info.value.code == "FD-E502"
        allowed = Config(security=SecuritySettings(allow_cloud=True))
        assert select_translator("cloudy", allowed).name == "cloudy"
    finally:
        plugins.clear_cache()
