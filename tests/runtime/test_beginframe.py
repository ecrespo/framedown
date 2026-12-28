"""T-501 — deterministic BeginFrame capture (REQ-RND-004)."""

import base64
import hashlib
import sys
from pathlib import Path
from typing import Any

import pytest

from framedown.render import BrowserSession, capture_frames, in_thread
from framedown.render.session import resolve_capture
from framedown.spec.errors import RenderError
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


class _FakeCDP:
    def __init__(self, responses: list[dict[str, Any]]) -> None:
        self._responses = list(responses)
        self.calls: list[tuple[str, dict[str, Any] | None]] = []

    def send(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self.calls.append((method, params))
        if method == "HeadlessExperimental.beginFrame":
            return self._responses.pop(0)
        return {}


class _FakePage:
    def set_content(self, _html: str) -> None:
        pass


class _FakeContext:
    def __init__(self, cdp: _FakeCDP) -> None:
        self._cdp = cdp
        self.closed = False

    def new_page(self) -> _FakePage:
        return _FakePage()

    def new_cdp_session(self, _page: _FakePage) -> _FakeCDP:
        return self._cdp

    def close(self) -> None:
        self.closed = True


class _FakeBrowser:
    def __init__(self, context: _FakeContext) -> None:
        self._context = context

    def new_context(self, **_kwargs: Any) -> _FakeContext:
        return self._context


@pytest.mark.req("REQ-RND-004")
def test_beginframe_probe_retries_when_first_frame_has_no_screenshot() -> None:
    payload = base64.b64encode(b"png-bytes").decode("ascii")
    cdp = _FakeCDP([{"hasDamage": True}, {"hasDamage": True, "screenshotData": payload}])
    ctx = _FakeContext(cdp)
    session = BrowserSession(320, 180, capture="beginframe")

    assert session._beginframe_works(_FakeBrowser(ctx)) is True  # type: ignore[arg-type]
    assert ctx.closed is True
    assert sum(1 for m, _ in cdp.calls if m == "HeadlessExperimental.beginFrame") == 2


@pytest.mark.req("REQ-RND-004")
def test_beginframe_probe_returns_false_after_bounded_retries() -> None:
    cdp = _FakeCDP([{"hasDamage": True}, {"hasDamage": True}, {"hasDamage": True}, {"hasDamage": True}])
    ctx = _FakeContext(cdp)
    session = BrowserSession(320, 180, capture="beginframe")

    assert session._beginframe_works(_FakeBrowser(ctx)) is False  # type: ignore[arg-type]
    assert ctx.closed is True
    assert sum(1 for m, _ in cdp.calls if m == "HeadlessExperimental.beginFrame") == 3


@pytest.mark.req("REQ-RND-004")
def test_grabber_retries_when_beginframe_omits_screenshot_data() -> None:
    payload = base64.b64encode(b"png-bytes").decode("ascii")
    cdp = _FakeCDP([{"hasDamage": True}, {"hasDamage": True, "screenshotData": payload}])
    page = _FakePage()
    session = BrowserSession(320, 180, capture="beginframe")
    session._cdp[id(page)] = cdp  # type: ignore[assignment]

    grab = session.grabber(page)  # type: ignore[arg-type]
    assert grab() == b"png-bytes"
    assert sum(1 for m, _ in cdp.calls if m == "HeadlessExperimental.beginFrame") == 2


@pytest.mark.req("REQ-RND-004")
def test_grabber_raises_render_error_when_screenshot_data_never_arrives() -> None:
    cdp = _FakeCDP([{"hasDamage": True}, {"hasDamage": True}, {"hasDamage": True}, {"hasDamage": True}])
    page = _FakePage()
    session = BrowserSession(320, 180, capture="beginframe")
    session._cdp[id(page)] = cdp  # type: ignore[assignment]

    grab = session.grabber(page)  # type: ignore[arg-type]
    with pytest.raises(RenderError, match="BeginFrame returned no screenshot"):
        grab()
    assert sum(1 for m, _ in cdp.calls if m == "HeadlessExperimental.beginFrame") == 3
