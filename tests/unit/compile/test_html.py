"""T-112 — compiler (REQ-FMT-015/016, REQ-SEC-004, REQ-LAY-006)."""

import json
import re
from pathlib import Path

import pytest

from framedown.compile import compile_html
from framedown.parse.loader import loads
from framedown.spec import FormatError
from framedown.timeline import build_timeline

FIXTURES = Path(__file__).parents[2] / "fixtures"


def _compile(text: str, base_dir: Path = FIXTURES) -> tuple[str, list[str]]:
    video = loads(text, base_dir=base_dir)
    timeline, _ = build_timeline(video)
    result = compile_html(video, timeline)
    return result.html, [d.code for d in result.diagnostics]


@pytest.mark.req("REQ-FMT-015")
def test_raw_html_and_style_pass_through() -> None:
    html, _ = _compile('# A\n\n<div class="badge">new</div>\n\n<style>\n.badge { color: red }\n</style>\n')
    assert '<div class="badge">new</div>' in html
    assert ".badge { color: red }" in html


@pytest.mark.req("REQ-SEC-004")
def test_scripts_stripped() -> None:
    html, codes = _compile('# A\n\n<script>alert(1)</script>\n\n<img src="x.png" onerror="alert(2)">\n')
    body = html.split('<script type="application/json"')[0]
    assert "alert(1)" not in body
    assert "onerror" not in body
    assert codes.count("FD-W105") == 2


@pytest.mark.req("REQ-FMT-016")
def test_style_overrides_become_css_variables() -> None:
    html, _ = _compile(
        "---\nstyle: {accent: '#ff0', font: Georgia, font_scale: 1.5}\n---\n<!-- bg: #123456, color: white -->\n# A\n"
    )
    assert re.search(r":root\s*\{[^}]*--fd-accent: #ff0;[^}]*--fd-font: Georgia;", html)
    assert re.search(r'\[data-scene="s1"\]\s*\{[^}]*--fd-bg: #123456;[^}]*--fd-bg-image: none;', html)
    assert re.search(r'\[data-scene="s1"\]\s*\{[^}]*--fd-fg: white;', html)
    assert "font-size: 30px" in html  # 1080 / 54 * 1.5


@pytest.mark.req("REQ-FMT-016")
def test_style_values_cannot_break_out_of_css() -> None:
    html, _ = _compile("<!-- bg: red;}</style><script>x() -->\n# A\n")
    assert "</style><script>x()" not in html


@pytest.mark.req("REQ-LAY-006")
def test_fonts_embedded_as_data_urls() -> None:
    html, _ = _compile("# A\n")
    faces = re.findall(r"@font-face\s*\{[^}]*\}", html)
    assert len(faces) == 4
    assert all("url(data:font/woff2;base64," in f for f in faces)
    assert "http://" not in html.replace("http://www.w3.org", "")
    assert "https://" not in html


def test_images_are_inlined_as_data_urls() -> None:
    html, _ = _compile("![](assets/red.png)\n")
    assert 'src="data:image/png;base64,' in html


def test_missing_image_is_an_error() -> None:
    with pytest.raises(FormatError) as info:
        _compile("![](assets/nope.png)\n")
    assert [d.code for d in info.value.diagnostics] == ["FD-E012"]


def test_timeline_embedded_as_json() -> None:
    html, _ = _compile("<!-- duration: 2 -->\n# A\n---\n# B\n")
    payload = re.search(r'<script type="application/json" id="fd-timeline">(.*?)</script>', html, re.S)
    assert payload
    data = json.loads(payload[1])
    assert (data["version"], data["fps"], data["frames"], data["duration"]) == (1, 30, 210, 7.0)
    assert [s["id"] for s in data["scenes"]] == ["s1", "s2"]
    assert all({"target", "keyframes", "start", "duration", "easing"} <= set(a) for a in data["animations"])


def test_scene_sections_and_runtime_present() -> None:
    html, _ = _compile("# A\n---\n<!-- layout: stat -->\n# 42\n")
    assert html.count('<section class="fd-scene') == 2
    assert 'data-scene="s2"' in html
    assert "window.__fd" in html


@pytest.mark.parametrize(("size", "px"), [("16:9", "20px"), ("9:16", "20px"), ("1280x720", "13.333px")])
def test_root_font_size_scales_with_canvas(size: str, px: str) -> None:
    html, _ = _compile(f"---\nsize: {size}\n---\n# A\n")
    assert f"font-size: {px}" in html


@pytest.mark.req("REQ-CAP-005")
@pytest.mark.parametrize(("height", "expected"), [(1080, 228), (1920, 404), (540, 114)])
def test_caption_band_heights(height: int, expected: int) -> None:
    from framedown.compile.html import caption_band

    assert caption_band(height) == expected


@pytest.mark.req("REQ-CAP-008")
def test_caption_band_matches_base_css_geometry() -> None:
    from framedown.captions.cues import MAX_LINES
    from framedown.compile.html import (
        CAPTION_BOTTOM,
        CAPTION_FONT,
        CAPTION_GAP,
        CAPTION_LINE,
        CAPTION_PAD,
        caption_band,
    )

    html, _ = _compile("---\nsize: 1920x1080\n---\n# A\n")
    match = re.search(r"\.fd-captions\s*\{([^}]*)\}", html)
    assert match
    rule = match[1]
    assert f"bottom: {1080 * CAPTION_BOTTOM:g}px" in rule
    assert f"padding: {CAPTION_PAD:g}em " in rule
    assert f"{1080 * CAPTION_FONT:.3f}".rstrip("0").rstrip(".") + f"px/{CAPTION_LINE:g}" in rule
    # 2-line cue top edge sits at or below height - band + height * GAP
    box_height = 1080 * CAPTION_FONT * (MAX_LINES * CAPTION_LINE + 2 * CAPTION_PAD)
    top_edge = 1080 - 1080 * CAPTION_BOTTOM - box_height
    assert top_edge >= 1080 - caption_band(1080) + 1080 * CAPTION_GAP - 1e-6


def _scene_tag(html: str, scene_id: str) -> str:
    match = re.search(rf'<section[^>]*data-scene="{scene_id}"[^>]*>', html)
    assert match, f"scene {scene_id} not found"
    return match[0]


@pytest.mark.req("REQ-CAP-005")
def test_burn_sets_caption_band_only_on_narrated_scenes() -> None:
    html, _ = _compile(
        "---\nsize: 1920x1080\ncaptions: burn\nstyle: {font_scale: 1.4}\n---\n"
        "# Narrated\n> [!SAY] Hello world.\n---\n# Silent\n"
    )
    assert "--fd-caption-band: 228px" in _scene_tag(html, "s1")
    assert "--fd-caption-band" not in _scene_tag(html, "s2")


@pytest.mark.req("REQ-CAP-007")
@pytest.mark.parametrize("mode", ["on", "off"])
def test_non_burn_captions_never_set_caption_band(mode: str) -> None:
    html, _ = _compile(f"---\nsize: 1920x1080\ncaptions: {mode}\n---\n# Narrated\n> [!SAY] Hello.\n")
    assert "--fd-caption-band" not in _scene_tag(html, "s1")


@pytest.mark.req("REQ-CAP-005")
@pytest.mark.parametrize(("size", "band"), [("9:16", 404), ("1:1", 228), ("960x540", 114)])
def test_caption_band_scales_with_size_and_draft(size: str, band: int) -> None:
    html, _ = _compile(f"---\nsize: {size}\ncaptions: burn\n---\n# Hi\n> [!SAY] Spoken.\n")
    assert f"--fd-caption-band: {band}px" in _scene_tag(html, "s1")


@pytest.mark.req("REQ-CAP-005")
def test_caption_band_respects_output_language_and_fallback() -> None:
    src = (
        "---\nlang: en\nlanguages: [en, es]\ncaptions: burn\n---\n"
        "# Both\n> [!SAY] English fallback.\n---\n"
        "# Spanish only\n> [!SAY:es] Solo en español.\n"
    )
    video = loads(src, base_dir=FIXTURES)
    tl_en, _ = build_timeline(video, lang="en")
    html_en = compile_html(video, tl_en).html
    assert "--fd-caption-band: 228px" in _scene_tag(html_en, "s1")
    assert "--fd-caption-band" not in _scene_tag(html_en, "s2")

    tl_es, _ = build_timeline(video, lang="es")
    html_es = compile_html(video, tl_es).html
    # s1 falls back to source narration (en), s2 has Spanish narration directly
    assert "--fd-caption-band: 228px" in _scene_tag(html_es, "s1")
    assert "--fd-caption-band: 228px" in _scene_tag(html_es, "s2")
