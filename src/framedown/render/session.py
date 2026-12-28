"""Headless Chromium session with a network guard (technical design §3.5, REQ-RND-002)."""

import base64
import logging
import os
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from types import TracebackType
from typing import Literal, Self

from playwright.sync_api import Browser, CDPSession, Error, Page, Playwright, Route, sync_playwright

from framedown.render.progress import ProgressCallback, ProgressEvent, progress_step
from framedown.spec.errors import DependencyError, RenderCancelled, RenderError

log = logging.getLogger("framedown.render")

INLINE_SCHEMES = ("data:", "blob:", "about:")  # the page itself is the only file: URL allowed
CHROMIUM_ARGS = [
    "--force-color-profile=srgb",
    "--font-render-hinting=none",
    "--disable-lcd-text",
    "--hide-scrollbars",
    "--disable-gpu",
    "--mute-audio",
    "--no-first-run",
]
BEGINFRAME_ARGS = [
    "--deterministic-mode",
    "--enable-begin-frame-control",
    "--run-all-compositor-stages-before-draw",
    "--disable-threaded-animation",
    "--disable-threaded-scrolling",
    "--disable-checker-imaging",
]
INSTALL_HINT = "Chromium headless shell is not installed; run `framedown install`"
Capture = Literal["auto", "beginframe", "screenshot"]
_BEGINFRAME_ATTEMPTS = 3


def _beginframe_png(cdp: CDPSession, *, attempts: int = _BEGINFRAME_ATTEMPTS) -> bytes:
    """Capture a PNG via ``HeadlessExperimental.beginFrame``, retrying if no screenshot is returned."""
    for _ in range(attempts):
        result = cdp.send("HeadlessExperimental.beginFrame", {"screenshot": {"format": "png"}})
        data = result.get("screenshotData")
        if data:
            return base64.b64decode(data)
    raise RenderError("BeginFrame returned no screenshot")


def resolve_capture(capture: Capture, *, platform: str = sys.platform) -> Literal["beginframe", "screenshot"]:
    """``FRAMEDOWN_CAPTURE`` overrides; ``auto`` is BeginFrame on Linux (REQ-RND-004)."""
    env = os.environ.get("FRAMEDOWN_CAPTURE")
    choice = env if env in {"beginframe", "screenshot"} else capture
    if choice == "auto":
        return "beginframe" if platform.startswith("linux") else "screenshot"
    return "beginframe" if choice == "beginframe" else "screenshot"


class BrowserSession:
    """Owns a Playwright instance and one browser; pages are created with ``open``."""

    def __init__(
        self,
        width: int,
        height: int,
        *,
        executable_path: Path | None = None,
        extra_args: list[str] | None = None,
        capture: Capture = "auto",
    ) -> None:
        self.width = width
        self.height = height
        env = os.environ.get("FRAMEDOWN_CHROMIUM")
        self.executable_path = executable_path or (Path(env) if env else None)
        self.args = [*CHROMIUM_ARGS, *(extra_args or [])]
        self.capture: Literal["beginframe", "screenshot"] = resolve_capture(capture)
        self._cdp: dict[int, CDPSession] = {}
        self.blocked: list[str] = []
        self._page_url: str | None = None
        self._pw: Playwright | None = None
        self._browser: Browser | None = None

    def _launch(self, args: list[str]) -> Browser:
        if self._pw is None:  # pragma: no cover - set by __enter__
            raise RuntimeError("BrowserSession is not started")
        try:
            return self._pw.chromium.launch(
                headless=True,
                args=args,
                executable_path=str(self.executable_path) if self.executable_path else None,
            )
        except Error as err:
            self._pw.stop()
            message = str(err)
            if "Executable doesn't exist" in message or "executable" in message.lower():
                raise DependencyError(INSTALL_HINT) from err
            raise RenderError(f"could not launch Chromium: {message.splitlines()[0]}") from err

    def _beginframe_works(self, browser: Browser) -> bool:
        context = browser.new_context(viewport={"width": 16, "height": 16})
        try:
            page = context.new_page()
            cdp = context.new_cdp_session(page)
            cdp.send("HeadlessExperimental.enable")
            page.set_content("<p>probe</p>")
            _beginframe_png(cdp)
            return True
        except (Error, RenderError) as err:
            log.info("BeginFrame unavailable, using screenshots: %s", str(err).splitlines()[0])
            return False
        finally:
            context.close()

    def __enter__(self) -> Self:
        self._pw = sync_playwright().start()
        if self.capture == "beginframe":
            browser = self._launch([*self.args, *BEGINFRAME_ARGS])
            if self._beginframe_works(browser):
                self._browser = browser
                return self
            browser.close()
            self.capture = "screenshot"
        self._browser = self._launch(self.args)
        return self

    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None:
        if self._browser is not None:
            self._browser.close()
        if self._pw is not None:
            self._pw.stop()

    @property
    def browser(self) -> Browser:
        if self._browser is None:
            raise RuntimeError("BrowserSession is not started")
        return self._browser

    def _guard(self, route: Route) -> None:
        url = route.request.url
        if url.startswith(INLINE_SCHEMES) or url == self._page_url:
            route.continue_()
            return
        self.blocked.append(url)
        log.warning("blocked network request during render: %s", url)
        route.abort("blockedbyclient")

    def open(self, html_path: Path) -> Page:
        context = self.browser.new_context(
            viewport={"width": self.width, "height": self.height},
            device_scale_factor=1,
            java_script_enabled=True,
            service_workers="block",
            reduced_motion="no-preference",
        )
        self._page_url = html_path.resolve().as_uri()
        context.route("**/*", self._guard)
        page = context.new_page()
        if self.capture == "beginframe":
            cdp = context.new_cdp_session(page)
            cdp.send("HeadlessExperimental.enable")
            self._cdp[id(page)] = cdp
        page._framedown_grab = self.grabber(page)  # type: ignore[attr-defined]
        page.goto(self._page_url, wait_until="load")
        page.evaluate("() => window.__fd.ready")
        return page

    def grabber(self, page: Page) -> Callable[[], bytes]:
        """PNG of the current state: a BeginFrame screenshot, or ``page.screenshot``."""
        cdp = self._cdp.get(id(page))
        if cdp is None:
            return lambda: page.screenshot(type="png", animations="allow", caret="hide", scale="css")

        def grab() -> bytes:
            return _beginframe_png(cdp)

        return grab


def grab_png(page: Page) -> bytes:
    """PNG of ``page`` with the capture method of the session that opened it."""
    grab: Callable[[], bytes] | None = getattr(page, "_framedown_grab", None)
    if grab is not None:
        return grab()
    return page.screenshot(type="png", animations="allow", caret="hide", scale="css")


def seek(page: Page, t: float) -> None:
    page.evaluate("t => window.__fd.seek(t)", t)


def capture_frames(
    page: Page,
    frames: range,
    *,
    fps: int,
    write: Callable[[bytes], None],
    progress: ProgressCallback | None = None,
    cancel: threading.Event | None = None,
    grab: Callable[[], bytes] | None = None,
) -> None:
    """Seek to each frame time and write a PNG (``grab``: BeginFrame or screenshot, REQ-RND-003/004)."""
    shoot = grab or (lambda: grab_png(page))
    total = len(frames)
    step = progress_step(total)
    for done, k in enumerate(frames, start=1):
        if cancel is not None and cancel.is_set():
            raise RenderCancelled("render cancelled")
        seek(page, k / fps)
        write(shoot())
        if progress is not None and (done % step == 0 or done == total):
            progress(ProgressEvent(stage="capture", frame=done, frames=total))
