"""T-110 — plugin discovery through entry points (REQ-LAY-005) and unknown names (REQ-LAY-003)."""

from importlib.metadata import EntryPoint

import pytest

from framedown import plugins
from framedown.spec import FormatError


class _FakeTheme:
    name = "sunrise"
    description = "fake"


@pytest.mark.req("REQ-LAY-005")
def test_builtin_theme_registered_via_entry_point() -> None:
    assert "midnight" in plugins.available("framedown.themes")


@pytest.mark.req("REQ-LAY-005")
def test_third_party_plugins_are_discovered(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = EntryPoint(name="sunrise", value="tests.unit.test_plugins:_FakeTheme", group="framedown.themes")
    real = plugins.entry_points

    def fake_entry_points(*, group: str) -> list[EntryPoint]:
        return [*real(group=group), fake] if group == "framedown.themes" else list(real(group=group))

    monkeypatch.setattr(plugins, "entry_points", fake_entry_points)
    plugins.clear_cache()
    try:
        assert {"midnight", "sunrise"} <= set(plugins.available("framedown.themes"))
        assert plugins.get_theme("sunrise").description == "fake"
    finally:
        plugins.clear_cache()


@pytest.mark.req("REQ-LAY-003")
def test_unknown_theme_lists_available() -> None:
    with pytest.raises(FormatError) as info:
        plugins.get_theme("neon")
    [diag] = info.value.diagnostics
    assert diag.code == "FD-E010"
    assert "midnight" in diag.message


@pytest.mark.req("REQ-LAY-003")
def test_default_theme_is_midnight() -> None:
    assert plugins.get_theme("midnight").name == "midnight"
