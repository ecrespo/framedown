"""T-116 — PNG snapshots at times and scene aliases (REQ-RND-006)."""

from pathlib import Path

import pytest
from framedown.render.snapshot import resolve_times, take_snapshots
from tests.helpers.browser import compile_text
from tests.helpers.png import png_size

from framedown.parse.loader import loads
from framedown.spec import FormatError
from framedown.timeline import build_timeline

DOC = "---\nsize: 320x180\nfps: 10\n---\n<!-- duration: 2 -->\n# A\n---\n<!-- duration: 3, transition: fade 1 -->\n# B\n"


@pytest.mark.req("REQ-RND-006")
def test_resolve_times_and_aliases() -> None:
    timeline, _ = build_timeline(loads(DOC))
    assert resolve_times(["0.33", 1, "s2", "s2.mid", "s2.in", "s1.end"], timeline) == [
        0.3,
        1.0,
        2.0,
        3.5,
        2.5,
        1.9,
    ]


@pytest.mark.req("REQ-RND-006")
@pytest.mark.parametrize("bad", ["s9", "x", "-1", "99"])
def test_resolve_times_rejects_unknown(bad: str) -> None:
    timeline, _ = build_timeline(loads(DOC))
    with pytest.raises(FormatError):
        resolve_times([bad], timeline)


@pytest.mark.req("REQ-RND-006")
def test_snapshots_written_as_pngs(tmp_path: Path) -> None:
    html = tmp_path / "build" / "index.html"
    html.parent.mkdir()
    html.write_text(compile_text(DOC), encoding="utf-8")
    paths = take_snapshots(html, [0.5, 2.5], out_dir=tmp_path / "shots", stem="demo", width=320, height=180)
    assert [p.name for p in paths] == ["demo-0.5.png", "demo-2.5.png"]
    assert all(png_size(p.read_bytes()) == (320, 180) for p in paths)
    assert paths[0].read_bytes() != paths[1].read_bytes()
