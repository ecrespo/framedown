"""T-118 — public Python API (REQ-PARSE-001, REQ-RND-001, REQ-SEC-001, REQ-SEC-002)."""

import shutil
from pathlib import Path

import pytest
from tests.helpers.media import ffprobe

import framedown
from framedown.spec import FormatError, SecurityError

FIXTURES = Path(__file__).parents[1] / "fixtures"
SMALL = "---\nsize: 320x180\nfps: 10\n---\n<!-- duration: 1 -->\n# A\n---\n<!-- duration: 1, transition: wipe 0.4 -->\n# B\n"


def _write(tmp_path: Path, text: str = SMALL, name: str = "video.md") -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.req("REQ-PARSE-001")
def test_load_and_loads_are_exported() -> None:
    video = framedown.load(FIXTURES / "reference_demo.md")
    assert isinstance(video, framedown.Video)
    assert framedown.loads("# A\n").scenes[0].layout == "title"


@pytest.mark.req("REQ-FMT-017")
def test_validate_returns_diagnostics(tmp_path: Path) -> None:
    assert framedown.validate(FIXTURES / "reference_demo.md") == []
    bad = _write(tmp_path, "<!-- layout: hexagon, transition: spin -->\n# A\n")
    codes = sorted(d.code for d in framedown.validate(bad))
    assert codes == ["FD-E004"]
    unknown_layout = _write(tmp_path, "<!-- layout: hexagon -->\n# A\n", "u.md")
    [diag] = framedown.validate(unknown_layout)
    assert (diag.code, diag.line, diag.scene) == ("FD-E011", 1, "s1")


def test_plan_returns_timeline() -> None:
    timeline = framedown.plan(framedown.load(FIXTURES / "reference_demo.md"))
    assert (timeline.duration, timeline.frames) == (28.0, 840)
    data = framedown.plan_json(timeline)
    assert "animations" not in data
    assert data["scenes"][1]["transition"]["name"] == "slide"


def test_plan_rejects_unknown_layout() -> None:
    with pytest.raises(FormatError):
        framedown.plan(framedown.loads("<!-- layout: hexagon -->\n# A\n"))


@pytest.mark.req("REQ-RND-001")
def test_render_small_video(tmp_path: Path) -> None:
    source = _write(tmp_path)
    result = framedown.render(framedown.load(source))
    assert result.outputs == [tmp_path / "video.mp4"]
    info = ffprobe(result.outputs[0])
    [video] = info["streams"]
    assert (video["width"], video["height"], int(video["nb_read_frames"])) == (320, 180, 20)


def test_snapshot_api(tmp_path: Path) -> None:
    video = framedown.load(_write(tmp_path))
    paths = framedown.snapshot(video, at=["s2.mid"], out_dir=tmp_path / "shots")
    assert [p.name for p in paths] == ["video-1.5.png"]


@pytest.mark.req("REQ-SEC-001")
def test_media_outside_root_is_rejected(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    shutil.copy(FIXTURES / "assets" / "red.png", tmp_path / "red.png")
    video = framedown.load(_write(project, "---\nsize: 320x180\n---\n![](../red.png)\n"))
    with pytest.raises(SecurityError) as info:
        framedown.render(video)
    assert info.value.code == "FD-E500"


@pytest.mark.req("REQ-SEC-001")
def test_output_outside_root_is_rejected(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    video = framedown.load(_write(project))
    with pytest.raises(SecurityError):
        framedown.render(video, output=tmp_path / "escape.mp4")


@pytest.mark.req("REQ-SEC-002")
def test_limits_checked_before_render(tmp_path: Path) -> None:
    (tmp_path / "framedown.toml").write_text("[limits]\nmax_duration = 1\n")
    with pytest.raises(SecurityError) as info:
        framedown.render(framedown.load(_write(tmp_path)))
    assert info.value.code == "FD-E501"
    assert not (tmp_path / "video.mp4").exists()


@pytest.mark.req("REQ-CLI-003")
def test_draft_half_resolution(tmp_path: Path) -> None:
    result = framedown.render(
        framedown.load(_write(tmp_path, SMALL.replace("320x180", "322x180"))), quality="draft"
    )
    [video] = ffprobe(result.outputs[0])["streams"]
    assert (video["width"], video["height"]) == (160, 90)
