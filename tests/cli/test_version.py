"""REQ-CLI-001: `framedown --version` prints the package version."""

import pytest
from typer.testing import CliRunner

from framedown import __version__
from framedown.cli import app


@pytest.mark.req("REQ-CLI-001")
def test_version_prints_package_version() -> None:
    result = CliRunner().invoke(app, ["--version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == f"framedown {__version__}"
