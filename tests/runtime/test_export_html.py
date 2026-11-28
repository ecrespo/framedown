"""T-204 — standalone HTML player export (REQ-EXP-002)."""

from pathlib import Path

import pytest
from playwright.sync_api import Browser

import framedown

DOC = "---\nsize: 640x360\nfps: 30\n---\n<!-- duration: 2 -->\n# One\n---\n<!-- duration: 2 -->\n# Two\n"


@pytest.mark.req("REQ-EXP-002")
def test_html_player_controls_drive_seek(browser: Browser, tmp_path: Path) -> None:
    source = tmp_path / "video.md"
    source.write_text(DOC, encoding="utf-8")
    out = framedown.export(framedown.load(source), "html", output=tmp_path / "player")
    assert out == tmp_path / "player" / "index.html"
    html = out.read_text(encoding="utf-8")
    assert "window.__fd" in html
    page = browser.new_page(viewport={"width": 800, "height": 600})
    try:
        page.goto(out.as_uri())
        page.evaluate("() => window.__fd.ready")
        assert page.locator("[data-fd-play]").count() == 1
        scrubber = page.locator("input[data-fd-scrub]")
        assert scrubber.get_attribute("max") == "4"
        scrubber.fill("3")
        scrubber.dispatch_event("input")
        page.wait_for_function(
            "() => getComputedStyle(document.querySelector('[data-scene=\"s2\"]')).visibility === 'visible'"
        )
        assert (
            page.evaluate("() => getComputedStyle(document.querySelector('[data-scene=\"s1\"]')).visibility")
            == "hidden"
        )
        scrubber.fill("0")
        scrubber.dispatch_event("input")
        page.locator("[data-fd-play]").click()
        page.wait_for_function("() => Number(document.querySelector('input[data-fd-scrub]').value) > 0.2")
        page.locator("[data-fd-play]").click()
        paused_at = float(scrubber.input_value())
        page.wait_for_timeout(200)
        assert float(scrubber.input_value()) == paused_at
    finally:
        page.close()


@pytest.mark.req("REQ-EXP-002")
def test_render_runtime_stays_clock_free() -> None:
    from framedown.runtime import runtime_source

    assert "performance.now" not in runtime_source()
