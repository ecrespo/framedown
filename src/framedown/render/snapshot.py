"""Snapshots: PNG frames at chosen times (REQ-RND-006)."""

import re
from pathlib import Path

from framedown.render.session import BrowserSession, seek
from framedown.render.threads import in_thread
from framedown.spec.errors import FormatError
from framedown.spec.models import Diagnostic, Timeline

_ALIAS = re.compile(r"^(?P<scene>[a-z][a-z0-9-]*?)(?:\.(?P<part>start|mid|in|end))?$")


def _bad(value: object, why: str) -> FormatError:
    return FormatError(
        [Diagnostic(code="FD-E013", severity="error", message=f"invalid time {value!r}: {why}")]
    )


def resolve_times(values: list[str | float | int], timeline: Timeline) -> list[float]:
    fps = timeline.fps
    last = (timeline.frames - 1) / fps
    scenes = {s.id: s for s in timeline.scenes}
    times: list[float] = []
    for value in values:
        text = str(value).strip()
        try:
            t = float(text)
        except ValueError:
            match = _ALIAS.match(text)
            if not match or match["scene"] not in scenes:
                raise _bad(
                    value, "expected seconds or a scene alias like s2, s2.mid, s2.in, s2.end"
                ) from None
            scene = scenes[match["scene"]]
            part = match["part"] or "start"
            t = {
                "start": scene.start,
                "mid": scene.start + scene.duration / 2,
                "in": scene.transition.start + scene.transition.duration / 2,
                "end": scene.end - 1 / fps,
            }[part]
        if t < 0 or t > last + 1e-9:
            raise _bad(value, f"outside the video (0–{last:g}s)")
        times.append(round(t * fps) / fps)
    return times


def _label(t: float) -> str:
    return f"{t:.3f}".rstrip("0").rstrip(".")


def take_snapshots(
    html_path: Path, times: list[float], *, out_dir: Path, stem: str, width: int, height: int
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)

    def work() -> list[Path]:
        paths = []
        with BrowserSession(width, height) as session:
            page = session.open(html_path)
            for t in times:
                seek(page, t)
                path = out_dir / f"{stem}-{_label(t)}.png"
                path.write_bytes(page.screenshot(type="png", animations="allow", caret="hide", scale="css"))
                paths.append(path)
        return paths

    return in_thread(work)
