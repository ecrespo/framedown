"""T-501 — deterministic BeginFrame capture (REQ-RND-004)."""

import hashlib
import sys
from pathlib import Path

import pytest

from framedown.render import BrowserSession, capture_frames, in_thread
from framedown.render.session import resolve_capture
from tests.helpers.browser import compile_text
from tests.helpers.png import png_size

DOC = (
    "---\nsize: 320x180\nfps: 10\n---\n<!-- duration: 1, enter: blur -->\n# Alpha\nText\n"
    "---\n<!-- duration: 1, transition: wipe 0.5 -->\n# Beta\n- one\n- two\n"
)


def _hashes(path: Path, capture: str) -> tuple[list[str], str]:
    out: list[str] = []
    mode: list[str] = []

    def work() -> None:
        with BrowserSession(320, 180, capture=capture) as session:  # type: ignore[arg-type]
            page = session.open(path)
            mode.append(session.capture)
            capture_frames(
                page,
                range(20),
                fps=10,
                write=lambda b: out.append(hashlib.sha256(b).hexdigest()),
                grab=session.grabber(page),
            )
            assert png_size(session.grabber(page)()) == (320, 180)

    in_thread(work)
    return out, mode[0]


@pytest.mark.req("REQ-RND-004")
@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="BeginFrame path is Linux-only")
def test_two_renders_have_identical_frame_hashes(tmp_path: Path) -> None:
    path = tmp_path / "index.html"
    path.write_text(compile_text(DOC), encoding="utf-8")
    first, mode = _hashes(path, "auto")
    second, _ = _hashes(path, "auto")
    assert mode == "beginframe"
    assert len(first) == 20
    assert first == second
    assert len(set(first)) > 5  # frames actually change


@pytest.mark.req("REQ-RND-004")
def test_resolve_capture(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FRAMEDOWN_CAPTURE", raising=False)
    assert resolve_capture("screenshot") == "screenshot"
    assert resolve_capture("auto", platform="darwin") == "screenshot"
    assert resolve_capture("auto", platform="linux") == "beginframe"
    monkeypatch.setenv("FRAMEDOWN_CAPTURE", "screenshot")
    assert resolve_capture("auto", platform="linux") == "screenshot"
