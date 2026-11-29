"""T-706 — Phase 7 gate: the examples render (REQ-DOC-004, REQ-DOC-005; plan §4)."""

import shutil
from pathlib import Path

import pytest
from tests.helpers.media import ffprobe

import framedown

EXAMPLES = Path(__file__).parents[2] / "examples"
pytestmark = [pytest.mark.e2e, pytest.mark.slow]


def _copy(tmp_path: Path, name: str) -> Path:
    target = tmp_path / name
    shutil.copytree(EXAMPLES / name, target, ignore=shutil.ignore_patterns("out", ".framedown"))
    return target


@pytest.mark.req("REQ-DOC-004")
def test_tour_renders_in_english_and_spanish_with_captions(tmp_path: Path) -> None:
    project = _copy(tmp_path, "01-framedown-tour")
    video = framedown.load(project / "video.md")
    result = framedown.render(
        video, output=project / "out" / "tour.mp4", quality="draft", langs=["en", "es"], tts="tone"
    )
    names = sorted(p.name for p in result.outputs)
    assert names == sorted(f"tour.{lang}.{ext}" for lang in ("en", "es") for ext in ("mp4", "srt", "vtt"))
    for lang in ("en", "es"):
        streams = {s["codec_type"] for s in ffprobe(project / "out" / f"tour.{lang}.mp4")["streams"]}
        assert streams == {"video", "audio"}
    spanish = (project / "out" / "tour.es.srt").read_text(encoding="utf-8")
    assert "Este vídeo se escribió en Markdown" in spanish


def test_tracks_example_renders_one_file_with_three_languages(tmp_path: Path) -> None:
    project = _copy(tmp_path, "03-multilingual-tracks")
    video = framedown.load(project / "video.md")
    out = project / "out" / "water.mp4"
    framedown.render(video, output=out, quality="draft", langs=["es", "en", "fr"], mode="tracks", tts="tone")
    streams = ffprobe(out)["streams"]
    audio = [s["tags"]["language"] for s in streams if s["codec_type"] == "audio"]
    subtitles = [s["tags"]["language"] for s in streams if s["codec_type"] == "subtitle"]
    assert audio == subtitles == ["spa", "eng", "fra"]


@pytest.mark.req("REQ-DOC-005")
def test_imported_marp_deck_renders(tmp_path: Path) -> None:
    project = _copy(tmp_path, "04-marp-deck")
    path = framedown.import_marp(project / "deck.md", output=project / "video.md")
    video = framedown.load(path)
    plan = framedown.plan(video)
    out = framedown.render(video, output=project / "out" / "deck.mp4", quality="draft", tts="tone").outputs[0]
    frames = int(ffprobe(out)["streams"][0]["nb_read_frames"])
    assert frames > plan.frames, "narrated slides last longer than the default duration"
