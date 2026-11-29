"""T-205 — the exported composition seeks through native WAAPI, as HyperFrames does (REQ-EXP-001)."""

import shutil
from pathlib import Path

import pytest
from playwright.sync_api import Browser

import framedown

DOC = "---\nsize: 640x360\nfps: 30\n---\n<!-- duration: 2 -->\n# One\n---\n<!-- duration: 3, transition: fade 1 -->\n# Two\n"


@pytest.mark.req("REQ-EXP-001")
def test_host_owns_visibility_and_waapi_seek_works(browser: Browser, tmp_path: Path) -> None:
    source = tmp_path / "video.md"
    source.write_text(DOC, encoding="utf-8")
    index = framedown.export(framedown.load(source), "hyperframes", output=tmp_path / "hf")
    page = browser.new_page(viewport={"width": 640, "height": 360})
    try:
        page.goto(index.as_uri())
        page.evaluate("() => window.__fd.ready")
        inline = page.evaluate(
            "() => [...document.querySelectorAll('[data-scene]')].map(e => e.style.visibility)"
        )
        assert inline == ["", ""]
        page.evaluate("() => document.getAnimations().forEach(a => { a.currentTime = 2500; a.pause(); })")
        opacity = page.evaluate(
            "() => getComputedStyle(document.querySelector('[data-scene=\"s2\"]')).opacity"
        )
        assert opacity == "0.5"
    finally:
        page.close()
    shutil.rmtree(tmp_path / "hf")
