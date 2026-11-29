"""T-408 — Phase 4 gate: translate, then render files and tracks (PRD G4, REQ-ENC-005, REQ-I18N-002, REQ-I18N-004)."""

import json
import shutil
import sys
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from framedown import cli
from tests.helpers.media import ffprobe
from tests.helpers.ssim import decode_gray, ssim

FIXTURE = Path(__file__).parents[1] / "fixtures" / "multilingual.md"
TRANSLATOR = """import json, sys
r = json.load(sys.stdin)
words = {"La caché importa": "Caching matters", "Lo difícil": "The hard part"}
print(json.dumps({"texts": [words.get(t, "EN " + t) for t in r["texts"]]}))
"""
pytestmark = [pytest.mark.e2e, pytest.mark.slow]
runner = CliRunner()


def _run(*args: str) -> dict[str, object]:
    result = runner.invoke(cli.app, [*args, "--json"])
    assert result.exit_code == 0, result.output
    return dict(json.loads(result.stdout))


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("multi")
    shutil.copy(FIXTURE, root / "video.md")
    (root / "tr.py").write_text(TRANSLATOR, encoding="utf-8")
    command = json.dumps([sys.executable, str(root / "tr.py")])
    (root / "framedown.toml").write_text(f"[translate]\ncommand = {command}\n", encoding="utf-8")
    return root


@pytest.mark.req("REQ-I18N-002")
def test_translate_then_keep_human_edits(project: Path) -> None:
    first = _run("translate", str(project / "video.md"), "--to", "en")
    assert first["updated"][0]["filled"] == 7  # 3 in s1 + 4 in s2  # type: ignore[index]
    catalog = project / "i18n" / "en.yaml"
    data = yaml.safe_load(catalog.read_text(encoding="utf-8"))
    data["entries"]["s2-e2-i1"].update(text="Knowing what to forget", origin="human")
    catalog.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    second = _run("translate", str(project / "video.md"), "--to", "en")
    assert (second["updated"][0]["filled"], second["updated"][0]["kept_human"]) == (0, 1)  # type: ignore[index]
    entries = yaml.safe_load(catalog.read_text(encoding="utf-8"))["entries"]
    assert entries["s2-e2-i1"]["text"] == "Knowing what to forget"
    assert entries["s1-e2"]["text"] == "Caching matters"


@pytest.mark.req("REQ-I18N-004")
def test_files_mode(project: Path) -> None:
    out = _run(
        "render", str(project / "video.md"), "-o", str(project / "v.mp4"), "--lang", "es,en", "--tts", "tone"
    )
    names = [Path(p).name for p in out["outputs"]]  # type: ignore[union-attr]
    assert names == ["v.es.mp4", "v.es.srt", "v.es.vtt", "v.en.mp4", "v.en.srt", "v.en.vtt"]
    assert "EN Cada" in (project / "v.en.srt").read_text(encoding="utf-8")
    durations = {
        lang: float(ffprobe(project / f"v.{lang}.mp4")["format"]["duration"]) for lang in ("es", "en")
    }
    assert abs(durations["es"] - durations["en"]) <= 1 / 30  # sync: longest
    shots = {}
    for lang in ("es", "en"):
        result = runner.invoke(
            cli.app,
            [
                "snapshot",
                str(project / "video.md"),
                "--at",
                "s1.end",
                "--lang",
                lang,
                "--out-dir",
                str(project / lang),
            ],
        )
        assert result.exit_code == 0, result.output
        [shots[lang]] = list((project / lang).glob("*.png"))
    assert (
        ssim(decode_gray(shots["es"].read_bytes()), decode_gray(shots["en"].read_bytes())) < 0.995
    )  # English text on screen


@pytest.mark.req("REQ-ENC-005")
def test_tracks_mode(project: Path) -> None:
    out = _run(
        "render",
        str(project / "video.md"),
        "-o",
        str(project / "all.mp4"),
        "--lang",
        "es,en",
        "--mode",
        "tracks",
        "--tts",
        "tone",
    )
    assert Path(out["outputs"][0]).name == "all.mp4"  # type: ignore[index]
    streams = ffprobe(project / "all.mp4")["streams"]
    assert [s["codec_type"] for s in streams].count("video") == 1
    audio = [s for s in streams if s["codec_type"] == "audio"]
    subs = [s for s in streams if s["codec_type"] == "subtitle"]
    assert [(s["codec_name"], s["tags"]["language"]) for s in audio] == [("aac", "spa"), ("aac", "eng")]
    assert [(s["codec_name"], s["tags"]["language"]) for s in subs] == [
        ("mov_text", "spa"),
        ("mov_text", "eng"),
    ]
