"""T-203 — static check rules (REQ-CHK-001, REQ-CHK-003, REQ-CHK-004)."""

from pathlib import Path

import pytest

import framedown
from framedown.check import static_findings

FIXTURES = Path(__file__).parents[2] / "fixtures"


def _codes(text: str, base: Path | None = None) -> list[tuple[str, str | None, int | None]]:
    video = framedown.loads(text, base_dir=base or FIXTURES)
    return [(d.code, d.scene, d.line) for d in static_findings(video)]


@pytest.mark.req("REQ-CHK-003")
def test_too_many_words_on_screen() -> None:
    words = " ".join(["word"] * 13)
    assert _codes(f"# Short\n---\n# Head\n{words}\n") == [("FD-W102", "s2", 3)]
    assert _codes("# Twelve words fit\n" + " ".join(["w"] * 9) + "\n") == []


@pytest.mark.req("REQ-CHK-003")
def test_code_is_not_counted() -> None:
    code = "\n".join(f"x{i} = {i}" for i in range(20))
    assert _codes(f"<!-- layout: code -->\n# Code\n```python\n{code}\n```\n") == []


@pytest.mark.req("REQ-CHK-003")
def test_mermaid_counts_only_its_labels() -> None:
    chain = "\n".join(f"  N{i}[Step] --> N{i + 1}[Step]" for i in range(5))
    assert _codes(f"<!-- layout: mermaid -->\n# Flow\n```mermaid\ngraph LR\n{chain}\n```\n") == []
    many = "\n".join(f"  N{i}[one two three] -->|go| N{i + 1}[four five six]" for i in range(3))
    assert _codes(f"# Flow\n```mermaid\ngraph LR\n{many}\n```\n") == [("FD-W102", "s1", 1)]


@pytest.mark.req("REQ-CHK-003")
def test_narration_rate() -> None:
    narration = " ".join(["palabra"] * 11)
    text = f"<!-- duration: 4 -->\n# A\n> [!SAY] {narration}\n"
    assert _codes(text) == [("FD-W103", "s1", 3)]
    ok = " ".join(["palabra"] * 10)
    assert _codes(f"<!-- duration: 4 -->\n# A\n> [!SAY] {ok}\n") == []


@pytest.mark.req("REQ-CHK-004")
def test_missing_media_and_music(tmp_path: Path) -> None:
    text = "---\nmusic: song.mp3\n---\n# A\n---\n![](missing.png)\n---\n![](assets/red.png)\n"
    assert _codes(text, tmp_path) == [("FD-E012", None, 1), ("FD-E012", "s2", 6), ("FD-E012", "s3", 8)]
    assert _codes(text.replace("music: song.mp3", "title: x"), FIXTURES) == [("FD-E012", "s2", 6)]


@pytest.mark.req("REQ-CHK-001")
def test_findings_have_required_fields() -> None:
    [finding] = static_findings(framedown.loads("# A\n" + " ".join(["w"] * 20) + "\n"))
    data = finding.model_dump()
    assert {"code", "severity", "scene", "line", "message"} <= data.keys()
    assert data["severity"] == "warning"


@pytest.mark.req("REQ-CHK-001")
def test_api_check_combines_validation(tmp_path: Path) -> None:
    path = tmp_path / "v.md"
    path.write_text("<!-- transition: spin -->\n# A\n![](nope.png)\n", encoding="utf-8")
    codes = sorted(d.code for d in framedown.check(path))
    assert codes == ["FD-E004"]
    path.write_text("# A\n![](nope.png)\n", encoding="utf-8")
    assert [d.code for d in framedown.check(path)] == ["FD-E012"]


@pytest.mark.req("REQ-CHK-006")
def test_caption_findings_noop_without_burn_or_narration(tmp_path: Path) -> None:
    from framedown.check import caption_findings
    from framedown.timeline import build_timeline

    video_on = framedown.loads("---\ncaptions: on\n---\n# A\n> [!SAY] Hi.\n")
    tl_on, _ = build_timeline(video_on)
    assert caption_findings(video_on, tl_on, tmp_path / "missing.html") == []

    video_silent = framedown.loads("---\ncaptions: burn\n---\n# A\n")
    tl_silent, _ = build_timeline(video_silent)
    assert caption_findings(video_silent, tl_silent, tmp_path / "missing.html") == []
