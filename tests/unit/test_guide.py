"""T-701 — the user guide cites real commands and its video snippets validate (REQ-DOC-001, REQ-DOC-002)."""

import re
from pathlib import Path

import pytest

import framedown
from tests.helpers.cli_docs import FENCE, assert_real_commands, command_lines, options_of, resolve

ROOT = Path(__file__).parents[2]
GUIDE = ROOT / "docs" / "guide.md"
SECTIONS = ("install", "write", "check", "render", "narration", "caption", "language", "marp", "example")
_FENCE = FENCE


def _guide() -> str:
    return GUIDE.read_text(encoding="utf-8")


@pytest.mark.req("REQ-DOC-001")
def test_guide_has_every_section() -> None:
    headings = [h.lower() for h in re.findall(r"^##+ (.+)$", _guide(), re.M)]
    for topic in SECTIONS:
        assert any(topic in h for h in headings), f"no section about {topic!r}"


@pytest.mark.req("REQ-DOC-001")
def test_guide_cites_only_real_commands_and_options() -> None:
    assert len(command_lines(_guide())) >= 15, "the guide should show the commands it explains"
    seen = assert_real_commands(_guide())
    for name in (
        "install",
        "doctor",
        "init",
        "validate",
        "plan",
        "check",
        "snapshot",
        "render",
        "translate",
        "marp",
    ):
        assert name in seen, f"the guide never runs `{name}`"


def test_resolve_rejects_unknown_commands_and_options() -> None:
    with pytest.raises(AssertionError):
        resolve("framedown publish video.md")
    command, options = resolve("framedown render video.md --lang es,en -o out.mp4")
    assert command.name == "render"
    assert options == ["--lang", "-o"]
    assert "--nope" not in options_of(command)


def video_snippets(text: str) -> list[str]:
    return [
        body
        for lang, body in _FENCE.findall(text)
        if lang == "markdown" and body.startswith("---\n") and "framedown:" in body.split("\n---", 1)[0]
    ]


@pytest.mark.req("REQ-DOC-002")
def test_guide_video_snippets_validate(tmp_path: Path) -> None:
    snippets = video_snippets(_guide())
    assert len(snippets) >= 2, "the guide needs complete video examples"
    for index, snippet in enumerate(snippets):
        errors = [
            d for d in framedown.validate(tmp_path / f"s{index}.md", text=snippet) if d.severity == "error"
        ]
        assert not errors, f"snippet {index}: {[str(d) for d in errors]}"
