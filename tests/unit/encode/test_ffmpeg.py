"""T-117 — ffmpeg discovery and command builders (REQ-ENC-001/002/003)."""

import builtins
from pathlib import Path

import pytest
from framedown.encode import ffmpeg as ff

from framedown.spec import DependencyError, FormatError


@pytest.mark.req("REQ-ENC-003")
def test_env_override_wins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = tmp_path / "my-ffmpeg"
    fake.write_text("#!/bin/sh\n")
    fake.chmod(0o755)
    monkeypatch.setenv("FRAMEDOWN_FFMPEG", str(fake))
    assert ff.find_ffmpeg() == fake


@pytest.mark.req("REQ-ENC-003")
def test_missing_ffmpeg_is_a_dependency_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FRAMEDOWN_FFMPEG", raising=False)
    monkeypatch.setenv("PATH", "")
    real_import = builtins.__import__

    def no_imageio(name: str, *args: object, **kwargs: object) -> object:
        if name.startswith("imageio_ffmpeg"):
            raise ImportError(name)
        return real_import(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(builtins, "__import__", no_imageio)
    with pytest.raises(DependencyError) as info:
        ff.find_ffmpeg()
    assert info.value.exit_code == 3
    assert "framedown[ffmpeg]" in str(info.value)
    assert "FRAMEDOWN_FFMPEG" in str(info.value)


@pytest.mark.req("REQ-ENC-001")
def test_mp4_arguments() -> None:
    args = ff.video_output_args(Path("o.mp4"), fps=30, width=1920, height=1080, quality="final")
    assert args[args.index("-c:v") + 1] == "libx264"
    assert args[args.index("-pix_fmt") + 1] == "yuv420p"
    assert args[args.index("-r") + 1] == "30"
    assert args[args.index("-crf") + 1] == "18"


@pytest.mark.req("REQ-ENC-002")
def test_webm_and_gif_arguments() -> None:
    webm = ff.video_output_args(Path("o.webm"), fps=30, width=1920, height=1080, quality="final")
    assert webm[webm.index("-c:v") + 1] == "libvpx-vp9"
    gif = ff.video_output_args(Path("o.gif"), fps=30, width=1920, height=1080, quality="final")
    graph = gif[gif.index("-filter_complex") + 1]
    assert "fps=15" in graph
    assert "scale=960:-2" in graph
    assert "palettegen" in graph
    assert "paletteuse" in graph


def test_draft_quality_is_faster() -> None:
    args = ff.video_output_args(Path("o.mp4"), fps=30, width=1920, height=1080, quality="draft")
    assert args[args.index("-preset") + 1] == "veryfast"
    assert args[args.index("-crf") + 1] == "28"


def test_unsupported_extension() -> None:
    with pytest.raises(FormatError):
        ff.video_output_args(Path("o.avi"), fps=30, width=64, height=64, quality="final")
