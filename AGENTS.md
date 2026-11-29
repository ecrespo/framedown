# framedown — guide for AI agents (AGENTS.md)

Read `specs/constitution.md` before any change. Its articles are binding.

## Workflow

- **Spec-Driven Development (spec-anchored).** `specs/` is the source of truth. Changes to
  approved specs go through `changes/<yyyy-mm>-<slug>/` (`proposal.md`, `delta-spec.md`,
  `tasks.md`) and are folded into `specs/` once approved.
- **Test-Driven Development.** For each task in `specs/tasks/`: write a failing test marked
  `@pytest.mark.req("REQ-…")` → commit `test(T-NNN): … [red]` → minimal code →
  commit `feat(T-NNN): … (REQ-…)` → refactor. Then update the task status, the traceability
  matrix and the execution log.
- Work in batches (first batch 3–5 tasks, then ≤ 8), and report after each one.
- Branches: `main` ← `develop` ← `feature/*`. Never push, tag or publish without explicit approval.
- Everything is written in English: specs, code, comments, commits, skills.
