"""T-203 — browser overflow rule (REQ-CHK-005)."""

from pathlib import Path

import pytest

import framedown


@pytest.mark.req("REQ-CHK-005")
def test_overflow_warning_names_element(tmp_path: Path) -> None:
    path = tmp_path / "v.md"
    long_word = "W" * 120
    path.write_text(f"---\nsize: 640x360\n---\n# Fine\n---\n# {long_word}\n", encoding="utf-8")
    findings = framedown.check(path, render=True)
    assert [(d.code, d.scene) for d in findings] == [("FD-W104", "s2")]
    assert "s2-e1" in findings[0].message
    assert framedown.check(path, render=False) == []
