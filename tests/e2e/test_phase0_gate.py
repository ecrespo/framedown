"""Phase 0 gate — REQ-PKG-001: the built wheel installs and `framedown --version` runs."""

import shutil
import subprocess
from pathlib import Path

import pytest

from framedown import __version__

ROOT = Path(__file__).parents[2]


@pytest.mark.e2e
@pytest.mark.req("REQ-PKG-001")
def test_wheel_installs_and_reports_version(tmp_path: Path) -> None:
    uv = shutil.which("uv")
    assert uv, "uv is required for the phase gate"
    dist = tmp_path / "dist"
    subprocess.run([uv, "build", "--wheel", "--out-dir", str(dist)], cwd=ROOT, check=True)
    wheel = next(dist.glob("framedown-*.whl"))
    venv = tmp_path / "venv"
    subprocess.run([uv, "venv", "--python", "3.14", str(venv)], check=True)
    python = venv / "bin" / "python"
    subprocess.run([uv, "pip", "install", "--python", str(python), str(wheel)], check=True)
    result = subprocess.run(
        [str(venv / "bin" / "framedown"), "--version"], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"framedown {__version__}"
