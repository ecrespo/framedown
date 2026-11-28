"""Constitution Art. 6 (quality gates) and Art. 3 (NOTICE) are wired into the repository."""

import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parents[2]


@pytest.mark.req("ART-6")
def test_pre_commit_runs_all_gates() -> None:
    config = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text())
    hook_ids = {hook["id"] for repo in config["repos"] for hook in repo["hooks"]}
    assert {"ruff", "ruff-format", "mypy", "bandit", "gitleaks"} <= hook_ids


@pytest.mark.req("ART-6")
def test_mypy_is_strict_on_core_modules() -> None:
    mypy = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["mypy"]
    strict = [o for o in mypy["overrides"] if o.get("strict")]
    modules = {m for o in strict for m in o["module"]}
    assert {
        "framedown.spec.*",
        "framedown.parse.*",
        "framedown.timeline.*",
        "framedown.compile.*",
        "framedown.i18n.*",
    } <= modules


@pytest.mark.req("ART-3")
def test_notice_present() -> None:
    notice = (ROOT / "NOTICE").read_text()
    assert "framedown" in notice
    assert "Apache License" in notice
