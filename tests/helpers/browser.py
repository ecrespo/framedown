"""Shared Playwright helpers for runtime, snapshot and golden tests."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import Browser, Page

from framedown.compile import compile_html
from framedown.parse.loader import loads
from framedown.timeline import build_timeline


def compile_text(text: str, base_dir: Path | None = None) -> str:
    video = loads(text, base_dir=base_dir)
    timeline, _ = build_timeline(video)
    return compile_html(video, timeline).html


@contextmanager
def open_html(browser: Browser, html: str, tmp_path: Path, width: int, height: int) -> Iterator[Page]:
    path = tmp_path / "index.html"
    path.write_text(html, encoding="utf-8")
    page = browser.new_page(viewport={"width": width, "height": height})
    try:
        page.goto(path.as_uri())
        page.evaluate("() => window.__fd.ready")
        yield page
    finally:
        page.close()


PageFactory = Callable[[str], Page]
