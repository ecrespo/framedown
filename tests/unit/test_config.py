"""T-114 — framedown.toml loading (data model §3.1)."""

from pathlib import Path

import pytest

from framedown.config import load_config
from framedown.spec import FormatError


@pytest.mark.req("REQ-SEC-002")
def test_defaults_without_file(tmp_path: Path) -> None:
    config = load_config(tmp_path)
    assert config.limits.max_duration == 1800
    assert (config.limits.max_width, config.limits.max_height) == (3840, 3840)
    assert config.security.allow_cloud is False
    assert config.security.allow_scripts is False
    assert config.render.workers == 1
    assert config.root == tmp_path.resolve()


@pytest.mark.req("REQ-SEC-001")
def test_file_found_in_parent_sets_root(tmp_path: Path) -> None:
    (tmp_path / "framedown.toml").write_text('[limits]\nmax_duration = 60\n[project]\nroot = "."\n')
    nested = tmp_path / "videos"
    nested.mkdir()
    config = load_config(nested)
    assert config.limits.max_duration == 60
    assert config.root == tmp_path.resolve()
    assert config.path == tmp_path / "framedown.toml"


def test_invalid_types_are_errors(tmp_path: Path) -> None:
    (tmp_path / "framedown.toml").write_text('[limits]\nmax_duration = "long"\n')
    with pytest.raises(FormatError) as info:
        load_config(tmp_path)
    assert [d.code for d in info.value.diagnostics] == ["FD-E013"]


def test_unknown_keys_are_warnings(tmp_path: Path) -> None:
    (tmp_path / "framedown.toml").write_text("[render]\nturbo = true\n")
    config = load_config(tmp_path)
    assert [d.code for d in config.warnings] == ["FD-W100"]
