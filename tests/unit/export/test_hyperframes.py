"""T-205 — HyperFrames composition export (REQ-EXP-001, REQ-CLI-007)."""

import json
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path

import pytest
from typer.testing import CliRunner

import framedown
from framedown import cli

FIXTURES = Path(__file__).parents[2] / "fixtures"
DOC = (
    "---\nsize: 640x360\nfps: 30\n---\n<!-- duration: 2 -->\n# One\n---\n"
    "<!-- duration: 3, transition: fade 1 -->\n# Two\n![](assets/red.png)\n---\n"
    "<!-- duration: 2, transition: wipe 0.5 -->\n# Three\n"
)


class _Collect(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, dict(attrs)))


def _export(tmp_path: Path) -> Path:
    shutil.copytree(FIXTURES / "assets", tmp_path / "assets")
    source = tmp_path / "video.md"
    source.write_text(DOC, encoding="utf-8")
    return framedown.export(framedown.load(source), "hyperframes", output=tmp_path / "hf")


@pytest.mark.req("REQ-EXP-001")
def test_composition_root_and_clips(tmp_path: Path) -> None:
    index = _export(tmp_path)
    assert index == tmp_path / "hf" / "index.html"
    parser = _Collect()
    parser.feed(index.read_text(encoding="utf-8"))
    [root] = [a for _, a in parser.tags if "data-composition-id" in a]
    assert (root["data-composition-id"], root["data-width"], root["data-height"]) == (
        "framedown",
        "640",
        "360",
    )
    assert (root["data-duration"], root["data-fps"]) == ("7", "30")
    clips = [a for t, a in parser.tags if t == "section"]
    timeline = framedown.plan(framedown.load(tmp_path / "video.md"))
    assert [c["id"] for c in clips] == ["s1", "s2", "s3"]
    for clip, scene in zip(clips, timeline.scenes, strict=True):
        assert "clip" in (clip["class"] or "").split()
        assert float(clip["data-start"] or 0) == scene.start
        assert float(clip["data-duration"] or 0) == pytest.approx(scene.visible_end - scene.start)
    assert [c["data-track-index"] for c in clips] == ["1", "2", "1"]


@pytest.mark.req("REQ-EXP-001")
def test_runtime_host_flag_and_assets(tmp_path: Path) -> None:
    html = _export(tmp_path).read_text(encoding="utf-8")
    data = json.loads(re.search(r'id="fd-timeline">(.*?)</script>', html, re.S)[1])  # type: ignore[index]
    assert data["host"] == "hyperframes"
    assert (tmp_path / "hf" / "assets" / "red.png").read_bytes() == (
        FIXTURES / "assets" / "red.png"
    ).read_bytes()
    assert "https://" not in html


@pytest.mark.req("REQ-EXP-001", "REQ-CLI-007")
def test_cli_export(tmp_path: Path) -> None:
    source = tmp_path / "video.md"
    source.write_text("---\nsize: 320x180\n---\n# A\n", encoding="utf-8")
    runner = CliRunner()
    for fmt in ("hyperframes", "html"):
        result = runner.invoke(cli.app, ["export", str(source), "--format", fmt, "-o", str(tmp_path / fmt)])
        assert result.exit_code == 0, result.stderr
        assert result.stdout.strip() == str(tmp_path / fmt / "index.html")
    bad = runner.invoke(cli.app, ["export", str(source), "--format", "pdf"])
    assert bad.exit_code == 2
