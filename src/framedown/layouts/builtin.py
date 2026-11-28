"""Built-in layouts of Phase 1: title, list, stat, bars, code, media."""

from importlib.resources import files
from pathlib import Path
from typing import Any

from framedown.layouts.base import BaseLayout
from framedown.spec.models import AnimationSpec, Scene, SceneTiming, Video

BAR_DURATION = 0.8
BAR_STAGGER = 0.1
BAR_DELAY = 0.2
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


class CodeLayout(BaseLayout):
    name = "code"
    description = "Headline and a syntax-highlighted code block."
    blocks = "Optional `##` kicker and one fenced code block (≤ 12 lines)."
    example = "<!-- layout: code -->\n## Example\n```python\nprint('hello')\n```\n"
    template_name = "code.html.j2"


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
