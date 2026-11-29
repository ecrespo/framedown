# Constitution — framedown

> Version 1.1 · Ratified: 2026-11-28 · Last amendment: 2026-11-28
> Scope: the `framedown` repository (package `framedown`, its JS runtime, bundled skill, specs, CI).

This file holds the project's non-negotiable principles. Every later artifact (PRD, API
spec, technical design, data model, plans, tasks) ends with a *Constitution check* against
these articles. An exception without a written justification counts as a violation.

## Articles

### Art. 1 — Test first (TDD)
THE TEAM SHALL precede every change to production code under `src/` with an automated test
that cites a `REQ-*` id and fails before the change, and the git history SHALL show a
`test(T-NNN): … [red]` commit before the `feat(T-NNN)` / `fix(T-NNN)` commit for the same task.
*Rationale: when tests come first, every line of code exists because a requirement needed it,
and scope creep shows up in review.*

### Art. 2 — Traceability of MUST requirements
THE SYSTEM SHALL have at least one automated test marked `@pytest.mark.req("<REQ-ID>")` for
every MUST requirement before that requirement's task is marked done, and CI SHALL fail when
`specs/` lists a MUST requirement of a shipped phase that no collected test cites.
Line coverage SHALL be ≥ 90 % for `spec`, `parse`, `timeline`, `i18n`, `compile`, and ≥ 80 % overall.
*Rationale: coverage measures executed lines, not promises kept. The REQ marker shows which
promises a test actually checks.*

### Art. 3 — Licensing
THE SYSTEM SHALL depend, in its core install and in every optional extra, only on packages
under OSI-approved licenses compatible with Apache-2.0. GSAP, and any GPL/AGPL code (such as
piper), SHALL NOT be imported, vendored or declared as a dependency by the `framedown`
distribution; they may only exist as separately distributed plugins. Bundled fonts SHALL be
under the SIL Open Font License, and `NOTICE` SHALL list every bundled third-party asset.
CI SHALL run a license check over the resolved dependency set and fail on a disallowed license.
*Rationale: framedown is a tool other people embed and redistribute, so one copyleft or
use-restricted dependency would block that.*

### Art. 4 — Deterministic rendering
THE SYSTEM SHALL compute every frame only from (input files, configuration, frame index): no
wall-clock reads (`Date.now`, `performance.now`, `time.time` in the render path), no unseeded
randomness, no network access by Chromium during render, no `play()` of media or animations.
Frame times SHALL be quantized as `round(t · fps) / fps`, and fonts SHALL be embedded in the
compiled page. Two renders of the same input on the reference Linux environment SHALL produce
frames with SSIM ≥ 0.98 from Phase 1, and identical SHA-256 frame hashes from Phase 5.
*Rationale: a renderer whose output depends on timing can't be golden-tested, cached or
trusted in CI.*

### Art. 5 — Offline, fast feedback
THE SYSTEM's default test suite (no `slow`, `engines` or `e2e` marker) SHALL run with no
network access and SHALL complete in < 60 s on the CI Linux runner. Real TTS, translation and
speech-to-text engines SHALL run only in tests marked `slow` or `engines`. Fast tests use
fakes that implement the same plugin protocols.
*Rationale: TDD only works when the red→green loop takes seconds and never flakes on a
remote service.*

### Art. 6 — Quality gates
THE TEAM SHALL keep pre-commit (Ruff lint + format, mypy — strict on `spec`, `parse`,
`timeline`, `compile`, `i18n` —, Bandit, Gitleaks) and the matching CI jobs green. No commit
on `develop` or `main` SHALL be made with hooks bypassed (`--no-verify`), and no merge SHALL
happen with a red CI job.
*Rationale: when the gates are automated, style and security debates stay out of reviews.*

### Art. 7 — Secure by default
THE SYSTEM SHALL confine file reads and writes of the CLI's render path and of every MCP tool
to a configured project root (rejecting paths that resolve outside it, including through
symlinks); SHALL block all non-`file:`/`data:` requests from Chromium during render; SHALL
enforce configurable maximum duration and resolution; SHALL use a cloud service (TTS,
translation) only after an explicit opt-in in `framedown.toml` or a CLI flag; and SHALL keep
secrets out of the repository and its history.
*Rationale: AI agents drive framedown through MCP with content they didn't write, so the
default configuration has to be safe.*

### Art. 8 — Stable public contracts
THE TEAM SHALL change public behavior — the Markdown video format, CLI commands/options/exit
codes, MCP tools/resources/prompts, the `framedown` Python API, the `window.__fd` runtime
contract and plugin protocols — only through an approved Delta Spec under
`changes/<yyyy-mm>-<slug>/`, folded into `specs/` and released with a SemVer version bump and
a `CHANGELOG.md` entry. A breaking change in the Markdown format SHALL also bump the
`framedown:` format version.
*Rationale: authors' `.md` files and agents' tool calls must keep working across upgrades.*

### Art. 9 — Specs are the source of truth, in English
THE TEAM SHALL update `specs/` in the same pull request as the behavior it describes; code
that contradicts a spec SHALL be treated as a bug, and a spec found wrong SHALL be corrected
through a Delta Spec. Specs, skills, code, comments, commit messages and user docs SHALL be
written in English. Example content in videos and fixtures may use any language.
*Rationale: specs that drift from the code stop being read. One language keeps the project
open to contributors and to every agent.*

## Stack constraints

Decided once; not relitigated per feature.

| Area | Decision |
| --- | --- |
| Language | Python ≥ 3.14 (CI on 3.14); dependency-free ES2020 JavaScript runtime executed in Chromium |
| Rendering | Playwright for Python + `chromium-headless-shell`; seek-per-frame; BeginFrame via CDP on Linux, screenshot fallback elsewhere |
| Animation | Web Animations API only in core; GSAP only as an optional, separately installed adapter |
| Encoding | ffmpeg as a subprocess (system binary or `imageio-ffmpeg` extra) |
| Parsing / models | markdown-it-py + mdit-py-plugins → Pydantic 2; JSON Schema generated from the models |
| Templates | Jinja2 layouts and themes |
| CLI / MCP | Typer / FastMCP (stdio + streamable HTTP) |
| TTS | Plugin protocol; Kokoro default local engine; cloud engines opt-in; GPL engines external only |
| Tooling | uv, hatchling, Ruff, mypy, pytest (+ pytest-cov, hypothesis, syrupy, pytest-playwright), pre-commit, Bandit, Gitleaks |
| Branching | `main` (released) ← `develop` (integration) ← `feature/*`; no push, tag or publish without explicit human approval in chat |
| Release | `uv build` + `uv publish` via GitHub Actions Trusted Publishing, set up after the implementation is complete and approved |
| License | Apache-2.0 with `NOTICE` |

## Amendments

| Date | Article | Change | Reason | Approved by |
| --- | --- | --- | --- | --- |
| 2026-11-28 | Stack constraints | Minimum Python raised from 3.11 to 3.14 | Owner decision; every dependency (incl. kokoro, faster-whisper, fastmcp) resolves on 3.14 | Project owner (chat) |
| 2026-11-28 | Stack constraints | Phase 0 gate proven with a locally built wheel; PyPI publication deferred until the full implementation is approved | Owner decision | Project owner (chat) |

## Constitution check (to append to every artifact)

Each PRD, technical design, data model, plan and tasks file ends with a short section that
names the articles it touches and how it complies, or requests an exception with a reason.
