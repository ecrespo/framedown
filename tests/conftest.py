"""Shared pytest configuration: fast-suite budget guard (REQ-PERF-004)."""

import time

import pytest

from tools.budget import FAST_BUDGET_SECONDS, budget_exceeded

_START = time.monotonic()


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    elapsed = time.monotonic() - _START
    markexpr = session.config.getoption("markexpr") or ""
    if session.testscollected and budget_exceeded(elapsed, markexpr):
        reporter = session.config.pluginmanager.get_plugin("terminalreporter")
        if reporter is not None:
            reporter.write_line(
                f"fast suite took {elapsed:.1f}s, over the {FAST_BUDGET_SECONDS:.0f}s budget (REQ-PERF-004)",
                red=True,
            )
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
