"""T-708 — release 0.1.0: versions, plugin requirement, changelog (REQ-PKG-007)."""

import re
import tomllib
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.version import Version

ROOT = Path(__file__).parents[2]
CORE = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
PLUGIN = tomllib.loads((ROOT / "plugins" / "framedown-kokoro" / "pyproject.toml").read_text())["project"]


@pytest.mark.req("REQ-PKG-007")
def test_both_packages_share_the_released_version() -> None:
    assert CORE["version"] == PLUGIN["version"]
    assert Version(CORE["version"]) >= Version("0.1.1")


@pytest.mark.req("REQ-PKG-007")
def test_plugin_requires_an_existing_framedown() -> None:
    req = next(Requirement(r) for r in PLUGIN["dependencies"] if Requirement(r).name == "framedown")
    assert Version(CORE["version"]) in req.specifier, f"{req} must accept framedown {CORE['version']}"


@pytest.mark.req("REQ-PKG-007")
def test_changelog_has_a_section_for_the_version() -> None:
    changelog = (ROOT / "CHANGELOG.md").read_text()
    assert re.search(rf"^## \[{re.escape(CORE['version'])}\] - \d{{4}}-\d{{2}}-\d{{2}}$", changelog, re.M)
