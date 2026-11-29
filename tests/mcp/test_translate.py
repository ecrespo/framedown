"""T-407 — MCP translation by the connected agent (REQ-MCP-007, REQ-MCP-001)."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

DOC = "---\nlang: es\nlanguages: [es, en]\nsize: 160x90\nfps: 10\n---\n# Hola\nUn mundo.\n\n> [!SAY] Buenos días.\n"


@pytest.fixture
def spanish(project: Path) -> Path:
    (project / "es.md").write_text(DOC, encoding="utf-8")
    return project


@pytest.mark.req("REQ-MCP-007")
def test_translate_returns_pending_then_apply_writes_machine_entries(
    call: Callable[..., Any], spanish: Path
) -> None:
    out = call("translate", {"path": "es.md", "to": ["en"]}).structured_content
    [update] = out["updated"]
    assert (update["lang"], update["path"]) == ("en", "i18n/en.yaml")
    pending = {p["id"]: (p["kind"], p["source"]) for p in update["pending"]}
    assert pending == {
        "s1-say": ("narration", "Buenos días."),
        "s1-e1": ("text", "Hola"),
        "s1-e2": ("text", "Un mundo."),
    }
    applied = call(
        "apply_translations",
        {
            "path": "es.md",
            "lang": "en",
            "entries": [{"id": "s1-e1", "text": "Hello"}, {"id": "zzz", "text": "?"}],
        },
    ).structured_content
    assert applied == {"lang": "en", "path": "i18n/en.yaml", "filled": 1, "kept_human": 0, "unknown": ["zzz"]}
    entry = yaml.safe_load((spanish / "i18n" / "en.yaml").read_text(encoding="utf-8"))["entries"]["s1-e1"]
    assert (entry["text"], entry["origin"]) == ("Hello", "machine")
    again = call("translate", {"path": "es.md", "to": ["en"]}).structured_content
    assert {p["id"] for p in again["updated"][0]["pending"]} == {"s1-say", "s1-e2"}


@pytest.mark.req("REQ-MCP-007")
def test_apply_never_touches_human_entries(call: Callable[..., Any], spanish: Path) -> None:
    call("apply_translations", {"path": "es.md", "lang": "en", "entries": [{"id": "s1-e1", "text": "Hello"}]})
    path = spanish / "i18n" / "en.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["entries"]["s1-e1"]["origin"] = "human"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    out = call(
        "apply_translations", {"path": "es.md", "lang": "en", "entries": [{"id": "s1-e1", "text": "Hi"}]}
    )
    assert (out.structured_content["filled"], out.structured_content["kept_human"]) == (0, 1)


def test_translate_rejects_non_target_languages(call: Callable[..., Any], spanish: Path) -> None:
    result = call("translate", {"path": "es.md", "to": ["fr"]})
    assert result.is_error
    assert result.content[0].text.startswith("FD-E013")


@pytest.mark.req("REQ-MCP-001")
def test_render_tracks_without_sync_is_e401(call: Callable[..., Any], spanish: Path) -> None:
    result = call("render", {"path": "es.md", "lang": ["es", "en"], "mode": "tracks"})
    assert result.is_error
    assert result.content[0].text.startswith("FD-E401")
