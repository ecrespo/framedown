"""T-112 — the compiled page is stable for a fixture input (snapshot)."""

import re
from pathlib import Path

import pytest
from syrupy.assertion import SnapshotAssertion

from framedown.compile import compile_html
from framedown.parse.loader import load
from framedown.timeline import build_timeline

FIXTURE = Path(__file__).parents[1] / "fixtures" / "reference_demo.md"


@pytest.mark.req("REQ-FMT-015", "REQ-FMT-016")
def test_reference_compiled_html_snapshot(snapshot: SnapshotAssertion) -> None:
    video = load(FIXTURE)
    timeline, _ = build_timeline(video)
    html = compile_html(video, timeline).html
    html = re.sub(r"data:font/woff2;base64,[A-Za-z0-9+/=]+", "data:font/woff2;base64,<font>", html)
    html = re.sub(r"<script>\n.*?</script>", "<script>/* runtime */</script>", html, flags=re.S)
    assert compile_html(video, timeline).html == compile_html(video, timeline).html
    assert html == snapshot
