"""T-113 — the `window.__fd` WAAPI runtime (REQ-RT-001..008)."""

import base64
import json
import re
import struct
import zlib
from html import escape as html_escape
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page
from tests.helpers.browser import compile_text, open_html

from framedown.runtime import runtime_source

W, H = 640, 360
DOC = f"""---
size: {W}x{H}
fps: 30
---
<!-- duration: 2 -->
## Kick
# First
Body text
---
<!-- duration: 3, transition: fade 1, enter: blur -->
# Second
---
<!-- duration: 2, transition: slide 1, enter: zoom -->
# Third
---
<!-- duration: 2, transition: wipe 1, enter: wipe -->
# Fourth
---
<!-- duration: 2, transition: zoom 1 -->
# Fifth
"""

IDENTITY_TRANSFORM = {"none", "matrix(1, 0, 0, 1, 0, 0)"}
NO_FILTER = {"none", "blur(0px)"}

STYLE_JS = """() => [...document.querySelectorAll('[data-fd-id],[data-scene]')].map(el => {
  const s = getComputedStyle(el);
  return [el.dataset.fdId || el.dataset.scene, s.opacity, s.transform, s.filter, s.clipPath, s.visibility];
})"""


def _page(browser: Browser, tmp_path: Path, doc: str = DOC):  # type: ignore[no-untyped-def]
    return open_html(browser, compile_text(doc), tmp_path, W, H)


def _seek(page: Page, t: float) -> None:
    page.evaluate("t => window.__fd.seek(t)", t)


def _style(page: Page, selector: str, prop: str) -> str:
    return str(page.evaluate("([s, p]) => getComputedStyle(document.querySelector(s))[p]", [selector, prop]))


@pytest.mark.req("REQ-RT-001")
def test_runtime_contract_values(browser: Browser, tmp_path: Path) -> None:
    with _page(browser, tmp_path) as page:
        fd = page.evaluate(
            "() => ({v: __fd.version, d: __fd.duration, fps: __fd.fps, f: __fd.frames, w: __fd.width,"
            " h: __fd.height, ft: __fd.frameTime(45), seek: typeof __fd.seek})"
        )
    assert fd == {"v": 1, "d": 11.0, "fps": 30, "f": 330, "w": W, "h": H, "ft": 1.5, "seek": "function"}


@pytest.mark.req("REQ-RT-002")
def test_seek_is_order_independent(browser: Browser, tmp_path: Path) -> None:
    times = [0.0, 0.31, 2.5, 3.0, 4.6, 5.2, 7.5, 9.4, 10.9]
    with _page(browser, tmp_path) as page:
        fresh = {}
        for t in times:
            page.reload()
            page.evaluate("() => window.__fd.ready")
            _seek(page, t)
            fresh[t] = page.evaluate(STYLE_JS)
        for t in [*reversed(times), *times[::2]]:
            _seek(page, t)
            assert page.evaluate(STYLE_JS) == fresh[t], f"state differs at t={t}"


@pytest.mark.req("REQ-RT-003")
def test_runtime_source_has_no_clock_randomness_or_play() -> None:
    source = runtime_source()
    for forbidden in (
        "Date.now",
        "performance.now",
        "Math.random",
        "requestAnimationFrame",
        "setTimeout",
        "setInterval",
        ".play(",
    ):
        assert forbidden not in source, forbidden


@pytest.mark.req("REQ-RT-003")
def test_all_animations_are_paused(browser: Browser, tmp_path: Path) -> None:
    with _page(browser, tmp_path) as page:
        states = page.evaluate("() => document.getAnimations().map(a => a.playState)")
        _seek(page, 4.2)
        states += page.evaluate("() => document.getAnimations().map(a => a.playState)")
    assert states
    assert set(states) == {"paused"}


@pytest.mark.req("REQ-RT-004")
def test_scene_visibility(browser: Browser, tmp_path: Path) -> None:
    def visible(page: Page) -> list[str]:
        return list(
            page.evaluate(
                "() => [...document.querySelectorAll('[data-scene]')]"
                ".filter(e => getComputedStyle(e).visibility === 'visible').map(e => e.dataset.scene)"
            )
        )

    with _page(browser, tmp_path) as page:
        _seek(page, 1.0)
        assert visible(page) == ["s1"]
        _seek(page, 2.5)  # fade transition into s2
        assert visible(page) == ["s1", "s2"]
        _seek(page, 3.5)
        assert visible(page) == ["s2"]
        _seek(page, 11.0)
        assert visible(page) == ["s5"]


@pytest.mark.req("REQ-RT-005")
def test_transition_midpoints(browser: Browser, tmp_path: Path) -> None:
    with _page(browser, tmp_path) as page:
        _seek(page, 2.5)
        assert _style(page, '[data-scene="s2"]', "opacity") == "0.5"
        _seek(page, 5.5)
        assert _style(page, '[data-scene="s3"]', "transform") == f"matrix(1, 0, 0, 1, {W // 2}, 0)"
        _seek(page, 7.5)
        assert _style(page, '[data-scene="s4"]', "clipPath") == "inset(0px 50% 0px 0px)"
        _seek(page, 9.5)
        assert _style(page, '[data-scene="s5"]', "transform") == "matrix(0.9, 0, 0, 0.9, 0, 0)"
        assert _style(page, '[data-scene="s5"]', "opacity") == "0.5"


@pytest.mark.req("REQ-RT-006")
@pytest.mark.parametrize(
    ("scene", "start", "prop", "begin"),
    [
        ("s1", 0.0, "transform", "matrix(1, 0, 0, 1, 0, 40)"),
        ("s2", 2.0, "filter", "blur(12px)"),
        ("s3", 5.0, "transform", "matrix(0.8, 0, 0, 0.8, 0, 0)"),
        ("s4", 7.0, "clipPath", "inset(0px 100% 0px 0px)"),
    ],
)
def test_enter_effects(
    browser: Browser, tmp_path: Path, scene: str, start: float, prop: str, begin: str
) -> None:
    headline = f'[data-scene="{scene}"] .fd-headline'
    with _page(browser, tmp_path) as page:
        _seek(page, start)
        assert _style(page, headline, "opacity") == "0"
        assert _style(page, headline, prop) == begin
        _seek(page, start + 1.9)
        assert _style(page, headline, "opacity") == "1"
        assert _style(page, headline, "transform") in IDENTITY_TRANSFORM
        assert _style(page, headline, "filter") in NO_FILTER


def _png(width: int, height: int, rgb: tuple[int, int, int]) -> str:
    raw = b"".join(b"\x00" + bytes(rgb) * width for _ in range(height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(png).decode()


@pytest.mark.req("REQ-RT-007")
def test_seek_resolves_after_frame_images_decode(browser: Browser, tmp_path: Path) -> None:
    frames = [_png(4, 4, (255, 0, 0)), _png(8, 8, (0, 255, 0))]
    html = compile_text(f"---\nsize: {W}x{H}\n---\n# A\n")
    payload = html_escape(json.dumps({"start": 0, "fps": 1, "srcs": frames}), quote=True)
    tag = f'<img id="seq" data-fd-frames="{payload}">'
    html = html.replace('<div class="fd-stage">', '<div class="fd-stage">' + tag, 1)
    with open_html(browser, html, tmp_path, W, H) as page:
        _seek(page, 1.2)
        state = page.evaluate(
            "() => { const i = document.getElementById('seq'); return [i.complete, i.naturalWidth]; }"
        )
    assert state == [True, 8]


@pytest.mark.req("REQ-RT-008")
def test_ready_waits_for_fonts_and_images(browser: Browser, tmp_path: Path) -> None:
    with _page(browser, tmp_path) as page:
        fonts = page.evaluate("() => [...document.fonts].map(f => f.status)")
        family = _style(page, ".fd-headline", "fontFamily")
    assert fonts
    assert set(fonts) == {"loaded"}
    assert re.match(r'^"?Inter"?', family)
