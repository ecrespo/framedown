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


@pytest.mark.req("REQ-CHK-006")
def test_caption_band_overlap_warns_fd_w107(tmp_path: Path) -> None:
    fixtures = Path(__file__).parents[1] / "fixtures"
    img = (fixtures / "assets" / "red.png").read_bytes()
    (tmp_path / "red.png").write_bytes(img)
    path = tmp_path / "v.md"
    path.write_text(
        "---\nsize: 640x360\ncaptions: burn\n---\n"
        "# Narrated\n\n"
        '<div style="position:absolute;bottom:8px;left:20px">Badge</div>\n\n'
        "> [!SAY] Spoken here.\n"
        "---\n"
        "# Silent\n\n"
        '<div style="position:absolute;bottom:8px;left:20px">Badge</div>\n'
        "---\n"
        "<!-- layout: media -->\n"
        "![](red.png)\n\n"
        "> [!SAY] Full-bleed picture.\n",
        encoding="utf-8",
    )
    findings = [d for d in framedown.check(path, render=True) if d.code == "FD-W107"]
    assert [(d.code, d.scene, d.line) for d in findings] == [("FD-W107", "s1", 7)]
    assert "s1-e2" in findings[0].message

    # Not emitted when captions is on
    path.write_text(
        path.read_text(encoding="utf-8").replace("captions: burn", "captions: on"), encoding="utf-8"
    )
    assert [d for d in framedown.check(path, render=True) if d.code == "FD-W107"] == []
