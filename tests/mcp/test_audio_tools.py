"""T-309 — MCP `tts_preview` and `list_voices` (REQ-AUD-007)."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest


@pytest.mark.req("REQ-AUD-007")
def test_tts_preview_returns_path_and_duration(call: Callable[..., Any], project: Path) -> None:
    result = call("tts_preview", {"text": "Hola mundo", "lang": "es", "engine": "tone"})
    assert not result.is_error
    data = result.structured_content
    assert data["path"].startswith(".framedown/previews/")
    assert (project / data["path"]).is_file()
    assert data["duration"] > 0


def test_tts_preview_without_engine_is_a_coded_error(call: Callable[..., Any]) -> None:
    result = call("tts_preview", {"text": "Hi"})
    assert result.is_error
    assert "FD-E600" in result.content[0].text


def test_list_voices_filters_by_engine(call: Callable[..., Any]) -> None:
    voices = call("list_voices", {"engine": "tone"}).structured_content["voices"]
    assert [v["id"] for v in voices] == ["tone"]
