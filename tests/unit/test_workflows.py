"""REQ-PKG-006: CI and release workflows."""

from pathlib import Path
from typing import Any

import pytest
import yaml

WORKFLOWS = Path(__file__).parents[2] / ".github" / "workflows"


def _load(name: str) -> dict[str, Any]:
    data = yaml.safe_load((WORKFLOWS / name).read_text())
    # PyYAML parses the bare key `on` as boolean True.
    data["on"] = data.pop(True, data.get("on"))
    return data


def _run_steps(job: dict[str, Any]) -> str:
    return "\n".join(step.get("run", "") for step in job["steps"])


@pytest.mark.req("REQ-PKG-006")
def test_ci_has_required_jobs() -> None:
    ci = _load("ci.yml")
    jobs = ci["jobs"]
    assert {"lint", "types", "test", "licenses", "traceability", "slow", "smoke-cross-os"} <= set(jobs)
    assert "ruff check" in _run_steps(jobs["lint"])
    assert "mypy" in _run_steps(jobs["types"])
    assert "pytest" in _run_steps(jobs["test"])
    assert "-m" in _run_steps(jobs["slow"])
    assert jobs["slow"]["runs-on"] == "ubuntu-latest"
    oses = set(jobs["smoke-cross-os"]["strategy"]["matrix"]["os"])
    assert {"macos-latest", "windows-latest"} <= oses


@pytest.mark.req("REQ-PKG-006")
def test_release_uses_trusted_publishing_on_tags_only() -> None:
    release = _load("release.yml")
    assert set(release["on"]) == {"push"}
    assert release["on"]["push"] == {"tags": ["v*"]}
    publish = release["jobs"]["publish"]
    assert publish["permissions"]["id-token"] == "write"
    steps = _run_steps(publish) + _run_steps(release["jobs"]["build"])
    assert "uv build" in steps
    assert "uv publish" in steps
    assert "--trusted-publishing always" in steps


@pytest.mark.req("REQ-PKG-006")
def test_release_builds_both_packages_and_checks_the_tag() -> None:
    build = _run_steps(_load("release.yml")["jobs"]["build"])
    assert "uv build plugins/framedown-kokoro" in build
    assert "GITHUB_REF_NAME" in build, "the tag must be compared with both package versions"


@pytest.mark.req("REQ-PKG-006")
def test_each_package_publishes_from_its_own_environment() -> None:
    """One PyPI trusted publisher per project: distinct environments keep the OIDC claims apart."""
    jobs = _load("release.yml")["jobs"]
    targets = {job["environment"]: _run_steps(job) for job in jobs.values() if "environment" in job}
    assert set(targets) == {"pypi", "pypi-kokoro"}
    assert "dist/framedown-*" in targets["pypi"]
    assert "dist/framedown_kokoro-*" in targets["pypi-kokoro"]
    for job in jobs.values():
        if "environment" in job:
            assert job["permissions"]["id-token"] == "write"


@pytest.mark.req("REQ-CTR-001", "REQ-CTR-002")
def test_ci_builds_and_gates_the_container() -> None:
    jobs = _load("ci.yml")["jobs"]
    assert "docker" in jobs
    steps = " ".join(str(step.get("run", "")) for step in jobs["docker"]["steps"])
    assert "pytest -m docker" in steps
    slow = " ".join(str(step.get("run", "")) for step in jobs["slow"]["steps"])
    assert "not docker" in slow
