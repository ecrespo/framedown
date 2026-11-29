# framedown — Implementation Plan · Phase 0 (0.0.1)

| Field | Value |
| --- | --- |
| Status | Approved (owner pre-approval) |
| Branch | `feature/implementation` (from `develop`) |
| Tasks | `specs/tasks/framedown-phase-0-tasks.md` |

## 1. Summary
Repository skeleton: packaging (hatchling, extras, entry-point groups), the `framedown`
console script with `--version`, quality tooling (Ruff, mypy, Bandit, Gitleaks, pre-commit),
the pytest traceability plugin (`req` marker + PRD cross-check), a license gate, and CI/release
workflows. The PyPI name reservation is deferred (owner decision, constitution amendment).

## 2. Prerequisites
uv ≥ 0.11, Python 3.14, git, gitleaks binary (present locally), ffmpeg (for later phases).

## 3. Deliverables
| # | Deliverable | REQ |
| --- | --- | --- |
| D0.1 | `pyproject.toml` with core deps, extras, entry-point groups, markers | REQ-PKG-002, REQ-PKG-003 |
| D0.2 | `framedown --version` (Typer app) | REQ-CLI-001 |
| D0.3 | `.pre-commit-config.yaml`, Ruff/mypy/Bandit config, `.gitignore`, `NOTICE` | Art. 6 |
| D0.4 | `tests/conftest.py` `req` marker plugin + `tools/traceability.py` + fast-suite budget guard | Art. 2, REQ-PERF-004 |
| D0.5 | `tools/licenses.py` license allow-list gate | REQ-PKG-004 |
| D0.6 | `.github/workflows/ci.yml`, `release.yml` | REQ-PKG-006 |
| D0.7 | Phase gate e2e: wheel → clean venv → `framedown --version` | REQ-PKG-001 |

## 4. Phase gate (executable)
```
uv run pytest -m e2e tests/e2e/test_phase0_gate.py -q
```
The test runs `uv build --wheel`, creates a clean venv with `uv venv`, installs the wheel
there (`uv pip install --python <venv> dist/*.whl`), runs `<venv>/bin/framedown --version`,
and expects exit 0 with stdout `framedown 0.0.1`.

## 5. Risks and rollback
| Risk | Mitigation |
| --- | --- |
| Installing the wheel in the gate test needs dependency downloads | uv cache is warm locally; CI caches uv |
| pre-commit hooks slow down per-task commits | local `language: system` hooks running in the project venv |
Rollback: Phase 0 only adds files; reverting the branch restores the empty repo.

## Constitution check
Art. 1 (marker plugin), Art. 2 (traceability tool), Art. 3 (license gate), Art. 6 (hooks).
