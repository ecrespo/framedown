"""Phase 7 — the example projects validate, check clean and stay self-contained (REQ-DOC-003…006)."""

import re
from pathlib import Path

import pytest

import framedown

ROOT = Path(__file__).parents[2]
EXAMPLES = ROOT / "examples"
INDEX = EXAMPLES / "README.md"
_LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")
_MUSIC = re.compile(r"^music:\s*(?:\{\s*src:\s*)?([^\s,}]+)", re.M)


def example_videos() -> list[Path]:
    return sorted(EXAMPLES.glob("*/video.md"))


def referenced_files(text: str) -> list[str]:
    """Local files a video points at (images, clips, music); URLs and anchors are skipped."""
    refs = _LINK.findall(text) + _MUSIC.findall(text)
    return [r for r in refs if not re.match(r"^(https?:|data:|#)", r)]


def test_referenced_files_finds_media_and_music() -> None:
    text = "---\nmusic: {src: assets/bed.mp3, volume: 0.2}\n---\n![a](assets/a.png){kenburns}\n[x](https://e.org)\n"
    assert referenced_files(text) == ["assets/a.png", "assets/bed.mp3"]


@pytest.mark.req("REQ-DOC-003")
def test_examples_exist() -> None:
    assert example_videos()


@pytest.mark.req("REQ-DOC-003")
@pytest.mark.parametrize("video", example_videos(), ids=lambda p: p.parent.name)
def test_example_validates_and_checks_clean(video: Path) -> None:
    findings = framedown.check(video)
    assert not findings, [str(d) for d in findings]


@pytest.mark.req("REQ-DOC-003")
@pytest.mark.parametrize("video", example_videos(), ids=lambda p: p.parent.name)
def test_example_files_stay_inside_its_directory(video: Path) -> None:
    base = video.parent.resolve()
    for ref in referenced_files(video.read_text(encoding="utf-8")):
        target = (base / ref).resolve()
        assert target.is_relative_to(base), f"{ref} leaves {base.name}"
        assert target.is_file(), f"{ref} is missing"


@pytest.mark.req("REQ-DOC-003")
def test_index_lists_every_example_with_its_command() -> None:
    index = INDEX.read_text(encoding="utf-8")
    projects = sorted(p for p in EXAMPLES.iterdir() if p.is_dir() and not p.name.startswith("."))
    assert projects
    for project in projects:
        assert f"]({project.name}/)" in index, f"{project.name} is not linked"
        command = re.search(rf"framedown (render|import marp) examples/{re.escape(project.name)}/\S+", index)
        assert command, f"no command for {project.name}"
