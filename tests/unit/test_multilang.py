"""T-405 — several languages per render, `sync: longest` and FD-E401 (REQ-I18N-004, REQ-I18N-005, REQ-TL-007, REQ-CLI-009)."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import framedown
from framedown import cli
from framedown.api import plan_languages
from framedown.i18n.translate import apply_texts

DOC = """---
lang: es
languages: [es, en]
size: 160x90
fps: 10
sync: {sync}
---
<!-- duration: auto -->
# Hola

> [!SAY] Hola.
---
<!-- duration: 1 -->
# Fin
"""
EN = {"s1-e1": "Hello", "s1-say": "Good morning to every single one of you.", "s2-e1": "End"}


def _video(tmp_path: Path, sync: str = "independent") -> framedown.Video:
    path = tmp_path / "video.md"
    path.write_text(DOC.format(sync=sync), encoding="utf-8")
    video = framedown.load(path)
    apply_texts(video, "en", EN)
    return video


@pytest.mark.req("REQ-TL-007")
def test_sync_longest_uses_the_longest_language(tmp_path: Path) -> None:
    independent = plan_languages(_video(tmp_path), ["es", "en"], tts="tone")
    assert independent["en"].scenes[0].duration > independent["es"].scenes[0].duration
    longest = plan_languages(_video(tmp_path, "longest"), ["es", "en"], tts="tone")
    assert [s.duration for s in longest["es"].scenes] == [s.duration for s in longest["en"].scenes]
    assert longest["es"].scenes[0].duration == independent["en"].scenes[0].duration
    assert longest["es"].duration == longest["en"].duration


@pytest.mark.req("REQ-I18N-005")
def test_tracks_without_sync_longest_fails_before_rendering(tmp_path: Path) -> None:
    with pytest.raises(framedown.FormatError) as info:
        framedown.render(
            _video(tmp_path), output=tmp_path / "o.mp4", langs=["es", "en"], mode="tracks", tts="tone"
        )
    assert info.value.code == "FD-E401"
    assert not list(tmp_path.glob("o*"))


@pytest.mark.req("REQ-I18N-004")
@pytest.mark.req("REQ-CLI-009")
def test_files_mode_writes_one_video_per_language(tmp_path: Path) -> None:
    _video(tmp_path)
    result = CliRunner().invoke(
        cli.app,
        [
            "render",
            str(tmp_path / "video.md"),
            "-o",
            str(tmp_path / "out.mp4"),
            "--lang",
            "es,en",
            "--mode",
            "files",
            "--tts",
            "tone",
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    outputs = [Path(p).name for p in json.loads(result.stdout)["outputs"]]
    assert outputs == ["out.es.mp4", "out.es.srt", "out.es.vtt", "out.en.mp4", "out.en.srt", "out.en.vtt"]
    assert "Good" in (tmp_path / "out.en.srt").read_text(encoding="utf-8")
    assert "Hola." in (tmp_path / "out.es.srt").read_text(encoding="utf-8")


@pytest.mark.req("REQ-I18N-004")
@pytest.mark.req("REQ-ENC-005")
def test_tracks_mode_writes_one_file(tmp_path: Path) -> None:
    from tests.helpers.media import ffprobe

    video = _video(tmp_path, "longest")
    result = framedown.render(
        video, output=tmp_path / "all.mp4", langs=["es", "en"], mode="tracks", tts="tone"
    )
    assert [p.name for p in result.outputs] == [
        "all.mp4",
        "all.es.srt",
        "all.es.vtt",
        "all.en.srt",
        "all.en.vtt",
    ]
    streams = ffprobe(tmp_path / "all.mp4")["streams"]
    assert [s["tags"]["language"] for s in streams if s["codec_type"] == "audio"] == ["spa", "eng"]
    assert [s["codec_name"] for s in streams if s["codec_type"] == "subtitle"] == ["mov_text", "mov_text"]
