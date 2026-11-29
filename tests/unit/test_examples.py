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


TOUR = EXAMPLES / "01-framedown-tour" / "video.md"
TOUR_TOPICS = (
    ("install",),
    ("write",),
    ("validate",),
    ("snapshot",),
    ("render",),
    ("caption", "subtitle"),
    ("language",),
    ("skill",),
    ("claude code",),
    ("claude desktop",),
)


def catalog_gaps(video_path: Path, lang: str) -> list[str]:
    """Ids whose `lang` catalog entry is missing, empty or made for an older source text."""
    from framedown.i18n.catalog import catalog_path, load_catalog, short_hash, translatable

    video = framedown.load(video_path)
    path = catalog_path(video, lang)
    if not path.is_file():
        return ["<no catalog>"]
    entries = load_catalog(path, lang=lang, source_lang=video.lang).entries
    gaps = []
    for source in translatable(video, lang):
        entry = entries.get(source.id)
        if entry is None or not entry.text.strip() or entry.source_hash != short_hash(source.text):
            gaps.append(source.id)
    return gaps


@pytest.mark.req("REQ-DOC-004")
def test_tour_is_narrated_and_covers_every_topic() -> None:
    video = framedown.load(TOUR)
    assert video.lang == "en"
    assert "es" in video.languages
    assert all(scene.narration.get("en") for scene in video.scenes), "every scene is narrated"
    text = " ".join(
        " ".join([e.text for e in s.elements] + [n.text for n in s.narration.values()]) for s in video.scenes
    ).lower()
    for words in TOUR_TOPICS:
        assert any(w in text for w in words), f"the tour never covers {words[0]!r}"


@pytest.mark.req("REQ-DOC-004")
def test_tour_spanish_catalog_is_complete() -> None:
    assert catalog_gaps(TOUR, "es") == []


SHOWCASE = EXAMPLES / "02-feature-showcase" / "video.md"
TRACKS = EXAMPLES / "03-multilingual-tracks" / "video.md"


@pytest.mark.req("REQ-DOC-006")
def test_examples_use_every_layout_and_feature() -> None:
    from framedown.plugins import available

    layouts: set[str] = set()
    elements = []
    for path in example_videos():
        video = framedown.load(path)
        layouts |= {scene.layout for scene in framedown.plan(video).scenes}
        elements += [e for scene in video.scenes for e in scene.elements]
    assert set(available("framedown.layouts")) <= layouts, set(available("framedown.layouts")) - layouts
    assert any(e.code is not None and e.code.steps for e in elements), "code steps"
    assert any(e.kind == "mermaid" for e in elements), "Mermaid"
    assert any("kenburns" in e.attrs for e in elements), "Ken Burns"
    assert any(framedown.load(p).captions == "burn" for p in example_videos()), "burned captions"


@pytest.mark.req("REQ-DOC-006")
def test_multilingual_example_renders_tracks_with_complete_catalogs() -> None:
    video = framedown.load(TRACKS)
    assert video.sync == "longest"
    others = [lang for lang in video.languages if lang != video.lang]
    assert len(others) >= 2
    for lang in others:
        assert catalog_gaps(TRACKS, lang) == [], lang
    index = INDEX.read_text(encoding="utf-8")
    assert re.search(r"framedown render examples/03-multilingual-tracks/video\.md[^`]*--mode tracks", index)


DECK = EXAMPLES / "04-marp-deck" / "deck.md"


@pytest.mark.req("REQ-DOC-005")
def test_marp_deck_imports_to_a_valid_video(tmp_path: Path) -> None:
    import shutil

    shutil.copytree(DECK.parent, tmp_path / "deck", ignore=shutil.ignore_patterns("out", ".framedown"))
    deck = tmp_path / "deck" / "deck.md"
    assert deck.read_text(encoding="utf-8").startswith("---\nmarp: true")
    video = framedown.import_marp(deck, output=tmp_path / "deck" / "video.md")
    assert [d for d in framedown.validate(video) if d.severity == "error"] == []
    loaded = framedown.load(video)
    assert len(loaded.scenes) >= 4
    assert sum(bool(s.narration) for s in loaded.scenes) >= 3, "presenter notes become narration"


@pytest.mark.req("REQ-DOC-005")
def test_readme_links_the_guide_and_the_examples() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "](docs/guide.md)" in readme
    assert "](examples/)" in readme


VIDEOS = ROOT / "docs" / "videos"
RAW = "https://raw.githubusercontent.com/ecrespo/framedown/main/docs/videos/"
BLOB = "https://github.com/ecrespo/framedown/blob/main/docs/videos/"
RENDERED = ("tour.en", "tour.es", "showcase", "water", "deck")


@pytest.mark.req("REQ-DOC-005")
def test_readme_shows_every_example_video() -> None:
    """Absolute links: the README is also the PyPI page, where relative links break."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for name in RENDERED:
        assert (VIDEOS / f"{name}.mp4").is_file(), f"docs/videos/{name}.mp4 is missing"
        assert (VIDEOS / f"{name}.jpg").is_file(), f"docs/videos/{name}.jpg is missing"
        assert f"({BLOB}{name}.mp4)" in readme, f"README does not link {name}.mp4"
        assert f"({RAW}{name}.jpg)" in readme, f"README does not show the {name}.jpg cover"
