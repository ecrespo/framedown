"""SVG chart layouts `line` and `donut` (REQ-LAY-002, REQ-LAY-008).

Strokes use ``pathLength="1"`` with ``stroke-dasharray: 1`` and are revealed by animating
``stroke-dashoffset`` 1 → 0, finishing 1.2 s after the scene's enter lead.
"""

import math
from typing import Any

from framedown.layouts.base import BaseLayout
from framedown.spec.models import AnimationSpec, Scene, SceneTiming, Table, Video
from framedown.timeline.effects import LEAD_FACTOR

REVEAL = 1.2
VIEW_W, VIEW_H = 1600.0, 900.0
PLOT = (110.0, 70.0, 1550.0, 760.0)  # left, top, right, bottom
PALETTE = ["var(--fd-accent)", "#f59e0b", "#a78bfa", "#f472b6", "#60a5fa", "var(--fd-fg)"]
DONUT_R = 300.0
DONUT_C = (450.0, 450.0)


def _number(text: str) -> float:
    try:
        return float(text.strip().removesuffix("%").replace("_", ""))
    except ValueError:
        return 0.0


def _table(scene: Scene) -> tuple[str, Table | None]:
    element = next((e for e in scene.elements if e.kind == "table" and e.table), None)
    return (element.id, element.table) if element else ("", None)


def reveal_window(timing: SceneTiming) -> tuple[float, float]:
    start = timing.start + LEAD_FACTOR * timing.transition.duration
    end = min(start + REVEAL, timing.visible_end)
    return start, end


def _q(t: float, fps: int) -> float:
    return round(t * fps) / fps


def _draw(target: str, start: float, end: float) -> AnimationSpec:
    return AnimationSpec(
        target=target,
        keyframes=[{"strokeDashoffset": 1}, {"strokeDashoffset": 0}],
        start=start,
        duration=max(0.0, end - start),
        easing="cubic-bezier(.4,0,.2,1)",
    )


def line_series(scene: Scene) -> list[dict[str, Any]]:
    _, table = _table(scene)
    if table is None or not table.rows:
        return []
    columns = max(2, min(4, len(table.header)))
    names = table.header[1:columns]
    values = [[_number(row[c]) if c < len(row) else 0.0 for c in range(1, columns)] for row in table.rows]
    flat = [v for row in values for v in row]
    low, high = min(0.0, *flat), max(flat)
    span = (high - low) or 1.0
    left, top, right, bottom = PLOT
    count = len(table.rows)

    def x(i: int) -> float:
        return left + (right - left) * (i / (count - 1) if count > 1 else 0.5)

    def y(v: float) -> float:
        return bottom - (bottom - top) * (v - low) / span

    series = []
    for k, name in enumerate(names):
        points = [(round(x(i), 1), round(y(row[k]), 1)) for i, row in enumerate(values)]
        path = "M" + " L".join(f"{px},{py}" for px, py in points)
        series.append({"name": name, "points": points, "path": path, "color": PALETTE[k % len(PALETTE)]})
    return series


def line_labels(scene: Scene) -> list[dict[str, Any]]:
    _, table = _table(scene)
    if table is None:
        return []
    left, _, right, bottom = PLOT
    count = len(table.rows)
    return [
        {
            "text": row[0],
            "x": round(left + (right - left) * (i / (count - 1) if count > 1 else 0.5), 1),
            "y": bottom + 60,
        }
        for i, row in enumerate(table.rows)
    ]


def _arc(start: float, end: float) -> str:
    cx, cy = DONUT_C
    if end - start >= 0.9999:  # a full ring: two half arcs
        return (
            f"M{cx},{cy - DONUT_R} A{DONUT_R},{DONUT_R} 0 1 1 {cx},{cy + DONUT_R} "
            f"A{DONUT_R},{DONUT_R} 0 1 1 {cx},{cy - DONUT_R}"
        )
    a0, a1 = 2 * math.pi * start - math.pi / 2, 2 * math.pi * end - math.pi / 2
    x0, y0 = cx + DONUT_R * math.cos(a0), cy + DONUT_R * math.sin(a0)
    x1, y1 = cx + DONUT_R * math.cos(a1), cy + DONUT_R * math.sin(a1)
    large = 1 if end - start > 0.5 else 0
    return f"M{x0:.1f},{y0:.1f} A{DONUT_R},{DONUT_R} 0 {large} 1 {x1:.1f},{y1:.1f}"


def donut_arcs(scene: Scene) -> list[dict[str, Any]]:
    _, table = _table(scene)
    if table is None:
        return []
    values = [max(0.0, _number(row[1]) if len(row) > 1 else 0.0) for row in table.rows]
    total = sum(values) or 1.0
    arcs, cumulative = [], 0.0
    for k, (row, value) in enumerate(zip(table.rows, values, strict=True)):
        share = value / total
        arcs.append(
            {
                "label": row[0],
                "value": row[1] if len(row) > 1 else "",
                "percent": f"{share * 100:.0f}%",
                "path": _arc(cumulative, cumulative + share),
                "from": cumulative,
                "to": cumulative + share,
                "color": PALETTE[k % len(PALETTE)],
            }
        )
        cumulative += share
    return arcs


class LineLayout(BaseLayout):
    name = "line"
    description = "Line chart from a table `label | series…` (up to 3 series); lines draw in 1.2 s."
    blocks = "`#` headline and a table whose first column holds labels and the next 1–3 columns numbers."
    example = "<!-- layout: line -->\n# Weekly users\n| Week | Users |\n| --- | --- |\n| 1 | 120 |\n| 2 | 180 |\n| 3 | 260 |\n"
    template_name = "line.html.j2"

    def context(self, scene: Scene, video: Video) -> dict[str, Any]:
        return {
            "series": line_series(scene),
            "labels": line_labels(scene),
            "view": f"0 0 {VIEW_W:.0f} {VIEW_H:.0f}",
        }

    def animations(self, scene: Scene, timing: SceneTiming, video: Video) -> list[AnimationSpec]:
        element_id, table = _table(scene)
        if table is None:
            return []
        start, end = reveal_window(timing)
        start, end = _q(start, video.fps), _q(end, video.fps)
        return [
            _draw(f'[data-fd-line="{element_id}-s{k}"]', start, end)
            for k in range(1, len(line_series(scene)) + 1)
        ]


class DonutLayout(BaseLayout):
    name = "donut"
    description = "Donut chart from a table `label | value`; segments draw one after another in 1.2 s."
    blocks = "`#` headline and a two-column table `label | value` with numbers (shares of a whole)."
    example = "<!-- layout: donut -->\n# Where time goes\n| Task | Hours |\n| --- | --- |\n| Build | 5 |\n| Review | 3 |\n| Meetings | 2 |\n"
    template_name = "donut.html.j2"

    def context(self, scene: Scene, video: Video) -> dict[str, Any]:
        return {"arcs": donut_arcs(scene), "view": f"0 0 {2 * DONUT_C[0]:.0f} {2 * DONUT_C[1]:.0f}"}

    def animations(self, scene: Scene, timing: SceneTiming, video: Video) -> list[AnimationSpec]:
        element_id, table = _table(scene)
        if table is None:
            return []
        start, end = reveal_window(timing)
        span = end - start
        return [
            _draw(
                f'[data-fd-arc="{element_id}-a{k}"]',
                _q(start + span * arc["from"], video.fps),
                _q(start + span * arc["to"], video.fps),
            )
            for k, arc in enumerate(donut_arcs(scene), start=1)
        ]
