"""T-807 — Phase 8 gate: burned captions stay clear of scene content (REQ-CAP-005…008, REQ-CHK-006)."""

import shutil
from pathlib import Path

import pytest

import framedown
from framedown.audio.narration import synthesize_narration
from framedown.captions import build_cues, fill_timings
from framedown.compile import caption_band, compile_html
from framedown.compile.html import CAPTION_GAP
from framedown.render import BrowserSession, seek
from framedown.tts import select_engine
from tests.helpers.media import ffprobe

EXAMPLES = Path(__file__).parents[2] / "examples"
pytestmark = [pytest.mark.e2e, pytest.mark.slow]


def _copy_showcase(tmp_path: Path) -> Path:
    target = tmp_path / "02-feature-showcase"
    shutil.copytree(
        EXAMPLES / "02-feature-showcase", target, ignore=shutil.ignore_patterns("out", ".framedown")
    )
    return target


@pytest.mark.req("REQ-CAP-005", "REQ-CAP-006", "REQ-CAP-007", "REQ-CAP-008", "REQ-CHK-006")
def test_showcase_check_and_render_with_burned_captions(tmp_path: Path) -> None:
    project = _copy_showcase(tmp_path)
    source = project / "video.md"
    findings = framedown.check(source, render=True)
    bad = [d for d in findings if d.code in ("FD-W104", "FD-W107")]
    assert bad == [], [str(d) for d in bad]

    video = framedown.load(source)
    result = framedown.render(
        video, output=project / "out" / "showcase.mp4", quality="draft", tts="tone", workers=4
    )
    names = sorted(p.name for p in result.outputs)
    assert names == ["showcase.en.srt", "showcase.en.vtt", "showcase.mp4"]
    streams = {s["codec_type"] for s in ffprobe(project / "out" / "showcase.mp4")["streams"]}
    assert streams == {"video", "audio"}


@pytest.mark.req("REQ-CAP-005", "REQ-CAP-006", "REQ-CAP-008")
def test_showcase_scenes_never_intersect_two_line_burned_captions(tmp_path: Path) -> None:
    project = _copy_showcase(tmp_path)
    video = framedown.load(project / "video.md")
    engine = select_engine("tone")
    narration = synthesize_narration(video, lang="en", engine=engine, cache_dir=tmp_path / "tts")
    narration, _ = fill_timings(video, narration, "en")
    timeline = framedown.plan(video, lang="en", narration=narration)
    cues = build_cues(timeline.audio, lang="en")
    html_path = tmp_path / "index.html"
    html_path.write_text(
        compile_html(video, timeline, captions=cues, cache_dir=tmp_path / "video").html, encoding="utf-8"
    )

    w, h = video.width, video.height
    band = caption_band(h)
    limit = h - band
    min_caption_top = h - band + h * CAPTION_GAP

    target_layouts = {"mermaid", "line", "donut", "split"}
    checked = 0
    with BrowserSession(w, h) as session:
        page = session.open(html_path)
        for scene, timing in zip(video.scenes, timeline.scenes, strict=True):
            if scene.layout not in target_layouts:
                continue
            two_line = [
                c for c in cues if len(c.lines) == 2 and c.start >= timing.start and c.end <= timing.end
            ]
            assert two_line, f"no 2-line cue in {scene.id} ({scene.layout})"
            cue = two_line[-1]  # late in the scene so animations have completed
            seek_t = (cue.start + cue.end) / 2
            seek(page, seek_t)

            caption = page.evaluate(
                "() => { const e = document.querySelector('[data-fd-captions]');"
                " const r = e.getBoundingClientRect();"
                " return {vis: getComputedStyle(e).visibility, top: r.top, bottom: r.bottom,"
                " left: r.left, right: r.right}; }"
            )
            assert caption["vis"] == "visible", (scene.id, seek_t)
            assert caption["top"] >= min_caption_top - 1.0, (scene.id, caption, min_caption_top)
            assert caption["bottom"] <= h, (scene.id, caption)

            boxes = page.evaluate(
                "s => [...document.querySelectorAll("
                '`[data-scene="${s}"] [data-fd-id], [data-scene="${s}"] [data-fd-node], '
                '[data-scene="${s}"] .fd-axis-label, [data-scene="${s}"] .fd-legend`'
                ")].map(e => { const r = e.getBoundingClientRect();"
                " return {top: r.top, bottom: r.bottom, left: r.left, right: r.right}; })",
                scene.id,
            )
            assert boxes, scene.id
            for box in boxes:
                assert box["bottom"] <= limit + 0.5, (scene.id, scene.layout, box, limit)
                overlaps = (
                    box["right"] > caption["left"]
                    and box["left"] < caption["right"]
                    and box["bottom"] > caption["top"]
                    and box["top"] < caption["bottom"]
                )
                assert not overlaps, (scene.id, scene.layout, box, caption)
            checked += 1

    assert checked == 5  # mermaid, line, donut, split, reverse split
