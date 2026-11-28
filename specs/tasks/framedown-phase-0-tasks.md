# Tasks — framedown Phase 0

Conventions: `[P]` = parallel-safe. Status `[ ]` open, `[x] YYYY-MM-DD` done. Each Done names
a pytest node id or command. Commits: `test(T-NNN): … [red]` then `feat(T-NNN): …`.

### T-001 · Package skeleton and `--version`
- [x] 2026-11-28 **What:** `pyproject.toml` (hatchling, core deps, extras, entry-point groups, pytest markers incl. `req`), `src/framedown/__init__.py` (`__version__ = "0.0.1"`), `src/framedown/cli.py` (Typer app with `--version`).
- **REQ:** REQ-CLI-001, REQ-PKG-002, REQ-PKG-003
- **Files:** `pyproject.toml`, `src/framedown/__init__.py`, `src/framedown/cli.py`, `tests/cli/test_version.py`, `tests/unit/test_packaging.py`
- **Depends:** —
- **Done:** `uv run pytest tests/cli/test_version.py tests/unit/test_packaging.py`

### T-002 · Quality tooling [P]
- [x] 2026-11-28 **What:** Ruff + mypy + Bandit config in `pyproject.toml`, `.pre-commit-config.yaml` (ruff, ruff-format, mypy, bandit, gitleaks as local hooks), `.gitignore`, `NOTICE`.
- **REQ:** constitution Art. 6, Art. 3
- **Files:** `.pre-commit-config.yaml`, `.gitignore`, `NOTICE`, `tests/unit/test_tooling.py`
- **Depends:** T-001
- **Done:** `uv run pytest tests/unit/test_tooling.py` and `uv run pre-commit run --all-files`

### T-003 · Traceability plugin and fast-suite budget
- [x] 2026-11-28 **What:** register the `req` marker; `tools/traceability.py` parses the PRD tables (ID, priority, phase) and the collected `req` markers, and reports MUSTs of shipped phases without tests (exit 1). `tests/conftest.py` guards the fast-suite budget (60 s).
- **REQ:** constitution Art. 2, REQ-PERF-004
- **Files:** `tools/traceability.py`, `tests/conftest.py`, `tests/unit/test_traceability.py`
- **Depends:** T-001
- **Done:** `uv run pytest tests/unit/test_traceability.py`

### T-004 · License gate [P]
- [x] 2026-11-28 **What:** `tools/licenses.py` classifies the license metadata of every installed distribution against the allow-list and exits 1 on a violation.
- **REQ:** REQ-PKG-004
- **Files:** `tools/licenses.py`, `tests/unit/test_licenses.py`
- **Depends:** T-001
- **Done:** `uv run pytest tests/unit/test_licenses.py` and `uv run python tools/licenses.py`

### T-005 · CI and release workflows [P]
- [x] 2026-11-28 **What:** `ci.yml` (lint, types, fast tests, licenses, traceability, slow+e2e on Linux), `release.yml` (`uv build` + `uv publish` via Trusted Publishing, `on: push: tags: v*` only, `id-token: write`).
- **REQ:** REQ-PKG-006
- **Files:** `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `tests/unit/test_workflows.py`
- **Depends:** T-002
- **Done:** `uv run pytest tests/unit/test_workflows.py`

### T-006 · Phase 0 gate
- [x] 2026-11-28 **What:** e2e test: build the wheel, install it in a clean venv, run `framedown --version`.
- **REQ:** REQ-PKG-001
- **Files:** `tests/e2e/test_phase0_gate.py`
- **Depends:** T-001
- **Done:** `uv run pytest -m e2e tests/e2e/test_phase0_gate.py`

### T-007 · Delta 2026-11-cli-tui: rich core dependency, `tui` extra
- [x] 2026-11-28 **What:** add `rich` to core deps and the `tui` extra (`textual`), included in `all`.
- **REQ:** REQ-PKG-002 (modified)
- **Files:** `pyproject.toml`, `tests/unit/test_packaging.py`
- **Depends:** T-001
- **Done:** `uv run pytest tests/unit/test_packaging.py`

## Traceability matrix

| REQ | Tasks | Tests |
| --- | --- | --- |
| REQ-CLI-001 | T-001 | `tests/cli/test_version.py::test_version_prints_package_version` |
| REQ-PKG-002 | T-001, T-007 | `tests/unit/test_packaging.py::test_core_dependencies_and_extras` |
| REQ-PKG-003 | T-001 | `tests/unit/test_packaging.py::test_entry_point_groups_declared` |
| REQ-PERF-004 | T-003 | `tests/unit/test_traceability.py::test_budget_guard` |
| REQ-PKG-004 | T-004 | `tests/unit/test_licenses.py::*` |
| REQ-PKG-006 | T-005 | `tests/unit/test_workflows.py::*` |
| REQ-PKG-001 | T-006 | `tests/e2e/test_phase0_gate.py::test_wheel_installs_and_reports_version` |

## Execution log
| Date | Task | Note |
| --- | --- | --- |
| 2026-11-28 | T-001 | red c33c5da → green 8e4f433 |
| 2026-11-28 | T-002 | red → green b731abb; pre-commit hooks installed |
| 2026-11-28 | T-007 | red b21c225 → green dccbe54; the red commit missed `rich` in the expected set (format drift), fixed in 7779efb. Lesson: run test commands with `pipefail` |
| 2026-11-28 | T-003 | red → green; traceability via AST scan of `pytest.mark.req` |
| 2026-11-28 | T-004 | red → green 1549689 |
| 2026-11-28 | T-005 | red → green; `specs/SHIPPED_PHASE` drives the CI traceability job |
| 2026-11-28 | T-006 | Gate test only (no production change); passed on first run: wheel → clean venv → `framedown 0.0.1` |
