"""REQ-PKG-002 / REQ-PKG-003: declared dependencies, extras and entry-point groups."""

import tomllib
from pathlib import Path

import pytest

PYPROJECT = tomllib.loads((Path(__file__).parents[2] / "pyproject.toml").read_text())
CORE = {
    "markdown-it-py",
    "mdit-py-plugins",
    "pydantic",
    "jinja2",
    "typer",
    "rich",
    "playwright",
    "pyyaml",
    "pygments",
}


def _names(specs: list[str]) -> set[str]:
    out = set()
    for spec in specs:
        name = spec.split(";")[0]
        for sep in "<>=!~[ ":
            name = name.split(sep)[0]
        out.add(name.lower())
    return out


@pytest.mark.req("REQ-PKG-002", "REQ-AUD-008")
def test_core_dependencies_and_extras() -> None:
    project = PYPROJECT["project"]
    assert _names(project["dependencies"]) == CORE
    extras = project["optional-dependencies"]
    assert set(extras) == {"mcp", "captions", "ffmpeg", "preview", "tui", "all"}
    assert "textual" in _names(extras["tui"])
    assert "tui" in extras["all"][0]
    assert "fastmcp" in _names(extras["mcp"])
    all_extras = " ".join(" ".join(v) for v in extras.values())
    assert "kokoro" not in all_extras  # separate framedown-kokoro package (REQ-AUD-008)
    assert "faster-whisper" in _names(extras["captions"])
    assert "imageio-ffmpeg" in _names(extras["ffmpeg"])
    assert {"starlette", "uvicorn", "watchfiles"} <= _names(extras["preview"])
    assert project["scripts"]["framedown"] == "framedown.cli:app"


@pytest.mark.req("REQ-PKG-003")
def test_entry_point_groups_declared() -> None:
    groups = set(PYPROJECT["project"]["entry-points"])
    assert {
        "framedown.layouts",
        "framedown.themes",
        "framedown.tts",
        "framedown.translators",
        "framedown.adapters",
    } <= groups
