"""T-114 — root confinement (REQ-SEC-001) and limits (REQ-SEC-002)."""

from pathlib import Path

import pytest

from framedown.config import Config, Limits
from framedown.parse.loader import loads
from framedown.security import check_limits, confine
from framedown.spec import SecurityError
from framedown.timeline import build_timeline


@pytest.mark.req("REQ-SEC-001")
def test_paths_inside_root_are_allowed(tmp_path: Path) -> None:
    (tmp_path / "assets").mkdir()
    assert confine("assets/a.png", tmp_path, base=tmp_path) == (tmp_path / "assets" / "a.png").resolve()


@pytest.mark.req("REQ-SEC-001")
@pytest.mark.parametrize("ref", ["../secret.txt", "/etc/passwd", "assets/../../x"])
def test_paths_outside_root_are_rejected(tmp_path: Path, ref: str) -> None:
    root = tmp_path / "project"
    root.mkdir()
    with pytest.raises(SecurityError) as info:
        confine(ref, root, base=root)
    assert info.value.code == "FD-E500"
    assert info.value.exit_code == 5


@pytest.mark.req("REQ-SEC-001")
def test_symlink_escaping_root_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"x")
    (root / "link.png").symlink_to(outside)
    with pytest.raises(SecurityError):
        confine("link.png", root, base=root)


@pytest.mark.req("REQ-SEC-002")
def test_duration_limit() -> None:
    timeline, _ = build_timeline(loads("<!-- duration: 20 -->\n# A\n"))
    with pytest.raises(SecurityError) as info:
        check_limits(timeline, Config(limits=Limits(max_duration=10)))
    assert info.value.code == "FD-E501"


@pytest.mark.req("REQ-SEC-002")
def test_resolution_limit() -> None:
    timeline, _ = build_timeline(loads("---\nsize: 4000x2000\n---\n# A\n"))
    with pytest.raises(SecurityError) as info:
        check_limits(timeline, Config())
    assert info.value.code == "FD-E501"
    check_limits(build_timeline(loads("# A\n"))[0], Config())
