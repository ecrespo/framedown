"""Built-in layouts: title, list, stat, bars, code, media (Phase 1) and mermaid, quote, split (Phase 6)."""

from importlib.resources import files
from pathlib import Path
from typing import Any

from framedown.layouts.base import BaseLayout
from framedown.mermaid import MermaidError
from framedown.mermaid import layout as mermaid_layout
from framedown.mermaid import parse as parse_mermaid
from framedown.spec.models import AnimationSpec, Scene, SceneTiming, Video

BAR_DURATION = 0.8
BAR_STAGGER = 0.1
BAR_DELAY = 0.2
STEP_FADE = 0.25
STEP_DIM = 0.35
_CSS = Path(str(files("framedown.layouts") / "templates" / "layouts.css"))


def _number(text: str) -> float:
    try:
        return float(text.strip().removesuffix("%").replace("_", ""))
    except ValueError:
        return 0.0


def bar_rows(scene: Scene) -> list[dict[str, Any]]:
    table = next((e.table for e in scene.elements if e.kind == "table" and e.table), None)
    if table is None:
        return []
    values = [_number(row[1]) if len(row) > 1 else 0.0 for row in table.rows]
    peak = max(values, default=0.0)
    return [
        {"label": row[0], "value": row[1] if len(row) > 1 else "", "ratio": f"{(v / peak if peak else 0):g}"}
        for row, v in zip(table.rows, values, strict=True)
    ]


class TitleLayout(BaseLayout):
    name = "title"
    description = "Centered kicker, headline and supporting text."
    blocks = "Optional `##` kicker, `#` headline, one short paragraph."
    example = "<!-- layout: title, enter: blur -->\n## Explainer\n# One idea, one minute\nA short supporting line.\n"
    template_name = "title.html.j2"

    def css(self) -> str:
        return _CSS.read_text(encoding="utf-8")


class ListLayout(BaseLayout):
    name = "list"
    description = "Headline with a list whose items enter one by one."
    blocks = "`#` headline and a list of 2–4 short items."
    example = "<!-- layout: list -->\n# Three steps\n- Write scenes\n- Check frames\n- Render video\n"
    template_name = "list.html.j2"


class StatLayout(BaseLayout):
    name = "stat"
    description = "One big number or word as the headline, with a short explanation."
    blocks = "`#` headline holding the number or word; a paragraph explaining it."
    example = "<!-- layout: stat -->\n## Result\n# 40×\nFaster reads from memory.\n"
    template_name = "stat.html.j2"


def step_keyframes(steps: list[tuple[int, int]], line: int, span: float) -> list[dict[str, str | float]]:
    """Opacity keyframes of one code line over ``span`` seconds split into equal step windows."""
    window = span / len(steps)
    fade = min(STEP_FADE, window / 2)
    frames: list[dict[str, str | float]] = [{"opacity": 1.0, "offset": 0.0}]
    previous = 1.0
    for index, (first, last) in enumerate(steps):
        state = 1.0 if first <= line <= last else STEP_DIM
        start = index * window
        frames.append({"opacity": previous, "offset": start / span})
        frames.append({"opacity": state, "offset": (start + fade) / span})
        previous = state
    frames.append({"opacity": previous, "offset": 1.0})
    return frames


class CodeLayout(BaseLayout):
    name = "code"
    description = (
        'Headline and a syntax-highlighted code block; `{steps="1-3,4-6"}` highlights line ranges in turn.'
    )
    blocks = "Optional `##` kicker and one fenced code block (≤ 12 lines), optionally with steps."
    example = '<!-- layout: code -->\n## Example\n```python {steps="1-1,2-2"}\nx = 1\nprint(x)\n```\n'
    template_name = "code.html.j2"

    def animations(self, scene: Scene, timing: SceneTiming, video: Video) -> list[AnimationSpec]:
        specs: list[AnimationSpec] = []
        for element in scene.elements:
            if element.kind != "code" or element.code is None or not element.code.steps:
                continue
            enter = next((t for t in timing.elements if t.id == element.id), None)
            start = enter.end if enter else timing.start
            span = timing.visible_end - start
            if span <= 0:
                continue
            lines = len(element.code.source.rstrip("\n").split("\n"))
            specs += [
                AnimationSpec(
                    target=f'[data-fd-id="{element.id}"] .fd-line[data-line="{n}"]',
                    keyframes=step_keyframes(element.code.steps, n, span),
                    start=start,
                    duration=span,
                    easing="linear",
                )
                for n in range(1, lines + 1)
            ]
        return specs


class MediaLayout(BaseLayout):
    name = "media"
    description = "Full-bleed image (or video) with the headline overlaid."
    blocks = "One image `![alt](file.png)`, optional `#` headline overlay."
    example = "<!-- layout: media -->\n# The team\n![Team photo](photo.jpg)\n"
    template_name = "media.html.j2"


class BarsLayout(BaseLayout):
    name = "bars"
    description = "Animated horizontal bar chart from a two-column table (label | value)."
    blocks = "`#` headline and a two-column table `label | value` with numeric values."
    example = "<!-- layout: bars -->\n# Minutes per build\n| Step | Minutes |\n| --- | --- |\n| Install | 4 |\n| Tests | 11 |\n| Deploy | 2 |\n"
    template_name = "bars.html.j2"

    def context(self, scene: Scene, video: Video) -> dict[str, Any]:
        return {"rows": bar_rows(scene)}

    def animations(self, scene: Scene, timing: SceneTiming, video: Video) -> list[AnimationSpec]:
        table = next((e for e in scene.elements if e.kind == "table"), None)
        if table is None:
            return []
        fps = video.fps
        element = next((t for t in timing.elements if t.id == table.id), None)
        base = (element.start if element else timing.start) + BAR_DELAY
        rows = bar_rows(scene)
        latest = timing.end - BAR_DURATION - BAR_STAGGER * max(0, len(rows) - 1)
        base = max(timing.start, min(base, latest))
        return [
            AnimationSpec(
                target=f'[data-fd-bar="{table.id}-b{i}"]',
                keyframes=[{"transform": "scaleX(0)"}, {"transform": "scaleX(1)"}],
                start=round((base + (i - 1) * BAR_STAGGER) * fps) / fps,
                duration=BAR_DURATION,
                easing="cubic-bezier(.3,.8,.3,1)",
            )
            for i in range(1, len(rows) + 1)
        ]


MERMAID_STAGGER = 0.15
MERMAID_NODE = 0.4
MERMAID_EDGE = 0.4


class MermaidLayout(BaseLayout):
    name = "mermaid"
    description = (
        "Headline and a Mermaid flowchart drawn as SVG; nodes enter in rank order, edges draw after."
    )
    blocks = (
        "Optional `#` headline and one ```` ```mermaid ```` block: `graph`/`flowchart` TD|LR|… (API A.5.1)."
    )
    example = "<!-- layout: mermaid -->\n# How it works\n```mermaid\ngraph LR\nA[Markdown] --> B[Timeline] --> C[Video]\n```\n"
    template_name = "mermaid.html.j2"

    def animations(self, scene: Scene, timing: SceneTiming, video: Video) -> list[AnimationSpec]:
        specs: list[AnimationSpec] = []
        fps = video.fps
        for element in scene.elements:
            if element.kind != "mermaid" or element.code is None:
                continue
            try:
                placed = mermaid_layout(parse_mermaid(element.code.source))
            except MermaidError:
                continue
            enter = next((t for t in timing.elements if t.id == element.id), None)
            base = enter.start if enter else timing.start

            def at(t: float) -> float:
                return round(min(t, timing.visible_end - MERMAID_NODE) * fps) / fps

            starts: dict[str, float] = {}
            for k, node in enumerate(placed.nodes, start=1):
                starts[node.id] = at(base + node.rank * MERMAID_STAGGER)
                specs.append(
                    AnimationSpec(
                        target=f'[data-fd-node="{element.id}-n{k}"]',
                        keyframes=[
                            {"opacity": 0, "transform": "scale(.85)"},
                            {"opacity": 1, "transform": "scale(1)"},
                        ],
                        start=max(timing.start, starts[node.id]),
                        duration=MERMAID_NODE,
                    )
                )
            for k, edge in enumerate(placed.edges, start=1):
                if edge.source == edge.target:
                    continue
                start = max(timing.start, at(starts[edge.source] + MERMAID_NODE * 0.75))
                draw: list[dict[str, str | float]] = (
                    [{"opacity": 0}, {"opacity": 1}]
                    if edge.kind == "dotted"
                    else [{"strokeDashoffset": 1}, {"strokeDashoffset": 0}]
                )
                specs.append(
                    AnimationSpec(
                        target=f'[data-fd-edge="{element.id}-l{k}"]',
                        keyframes=draw,
                        start=start,
                        duration=MERMAID_EDGE,
                    )
                )
                if edge.label:
                    specs.append(
                        AnimationSpec(
                            target=f'[data-fd-edge-label="{element.id}-l{k}"]',
                            keyframes=[{"opacity": 0}, {"opacity": 1}],
                            start=start,
                            duration=MERMAID_EDGE,
                        )
                    )
        return specs


class QuoteLayout(BaseLayout):
    name = "quote"
    description = "A large quote with its attribution."
    blocks = "One blockquote `> text` and an attribution paragraph after it (`— Name`)."
    example = "<!-- layout: quote -->\n> Simple things should be simple.\n\n— Alan Kay\n"
    template_name = "quote.html.j2"


class SplitLayout(BaseLayout):
    name = "split"
    description = "Text on one side, a visual (image, video, code, table, Mermaid) on the other; `class: reverse` swaps."
    blocks = "Optional `##` kicker, `#` headline, short text, and one visual block."
    example = "<!-- layout: split -->\n# Before and after\nOne render per commit.\n\n![Chart](chart.png)\n"
    template_name = "split.html.j2"
