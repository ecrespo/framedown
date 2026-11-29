"""Constitution Art. 2 (traceability) and REQ-PERF-004 (fast-suite budget)."""

from pathlib import Path

import pytest
from tools.budget import budget_exceeded
from tools.traceability import find_req_markers, missing_musts, parse_prd

PRD = """
| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-FMT-001 | MUST | 1 | WHEN … |
| REQ-FMT-018 | SHOULD | 1 | IF … |
| REQ-AUD-001 | MUST | 3 | THE SYSTEM SHALL … |
| REQ-CLI-001 | MUST | 0 | WHEN … |
"""


@pytest.mark.req("ART-2")
def test_parse_prd_reads_id_priority_phase(tmp_path: Path) -> None:
    prd = tmp_path / "prd.md"
    prd.write_text(PRD)
    reqs = {r.id: r for r in parse_prd(prd)}
    assert set(reqs) == {"REQ-FMT-001", "REQ-FMT-018", "REQ-AUD-001", "REQ-CLI-001"}
    assert reqs["REQ-AUD-001"].priority == "MUST"
    assert reqs["REQ-AUD-001"].phase == 3


@pytest.mark.req("ART-2")
def test_find_req_markers_scans_tests(tmp_path: Path) -> None:
    (tmp_path / "test_a.py").write_text(
        'import pytest\n@pytest.mark.req("REQ-FMT-001")\ndef test_x(): ...\n'
        '@pytest.mark.req("REQ-CLI-001", "REQ-FMT-002")\ndef test_y(): ...\n'
        'pytestmark = pytest.mark.req("REQ-TL-001")\n'
    )
    assert find_req_markers(tmp_path) == {
        "REQ-FMT-001": ["test_a.py"],
        "REQ-CLI-001": ["test_a.py"],
        "REQ-FMT-002": ["test_a.py"],
        "REQ-TL-001": ["test_a.py"],
    }


@pytest.mark.req("ART-2")
def test_missing_musts_only_for_shipped_phases(tmp_path: Path) -> None:
    prd = tmp_path / "prd.md"
    prd.write_text(PRD)
    reqs = parse_prd(prd)
    assert missing_musts(reqs, {"REQ-CLI-001"}, phase=1) == ["REQ-FMT-001"]
    assert missing_musts(reqs, {"REQ-CLI-001", "REQ-FMT-001"}, phase=1) == []
    assert missing_musts(reqs, set(), phase=0) == ["REQ-CLI-001"]


@pytest.mark.req("REQ-PERF-004")
def test_budget_guard() -> None:
    fast = "not slow and not e2e and not engines"
    assert budget_exceeded(61.0, fast)
    assert not budget_exceeded(59.0, fast)
    assert not budget_exceeded(300.0, "slow")


@pytest.mark.req("ART-2")
def test_phase_labels_sort_between_numbers(tmp_path: Path) -> None:
    from tools.traceability import phase_key

    prd = tmp_path / "prd.md"
    prd.write_text(PRD + "| REQ-CTR-001 | MUST | 2b | THE SYSTEM SHALL … |\n")
    reqs = {r.id: r for r in parse_prd(prd)}
    assert reqs["REQ-CTR-001"].phase == "2b"
    assert phase_key("2") < phase_key("2b") < phase_key("3")
    covered = {"REQ-CLI-001", "REQ-FMT-001"}
    assert missing_musts(list(reqs.values()), covered, phase="2") == []
    assert missing_musts(list(reqs.values()), covered, phase="2b") == ["REQ-CTR-001"]
    assert "REQ-AUD-001" in missing_musts(list(reqs.values()), covered, phase="3")
