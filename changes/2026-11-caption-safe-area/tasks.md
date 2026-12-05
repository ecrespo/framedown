# Tasks — 2026-11-caption-safe-area (Phase 8 · 0.1.1)

> Source: `proposal.md`, `delta-spec.md` in this folder. Status: approved (2026-12-05).
> Conventions: `[ ]` pending · `[~]` in progress · `[x] <date>` done · `[!]` blocked.
> Each task: `test(T-8NN): REQ-… [red]` commit first, then `fix(T-8NN): … (REQ-…)`.
> First batch: T-801…T-803; report; then T-804…T-807.

### T-801 · Caption band arithmetic
- [x] 2026-12-05 **What:** move the caption geometry constants to one place in `compile/html.py`; add `caption_band(height) -> int`; build the `.fd-captions` rule from the same constants.
- **REQ:** REQ-CAP-005, REQ-CAP-008 · **Files:** `src/framedown/compile/html.py`, `tests/unit/compile/test_html.py` · **Depends on:** — · **Done:** `uv run pytest tests/unit/compile/test_html.py -k caption_band` (228 at 1080, 404 at 1920, 114 at 540)

### T-802 · `--fd-caption-band` on narrated scenes
- [x] 2026-12-05 **What:** `scenes_html` writes `--fd-caption-band: <band>px` on scenes with narration when `captions == "burn"`; nothing otherwise. Cover fallback narration, `--lang`, `tracks`, draft.
- **REQ:** REQ-CAP-005, REQ-CAP-007 · **Files:** `src/framedown/compile/html.py`, `tests/unit/compile/test_html.py`, `tests/snapshot/__snapshots__/test_compiled_html.ambr` · **Depends on:** T-801 · **Done:** `uv run pytest tests/unit/compile tests/snapshot`

### T-803 · Layouts keep content above the band
- [x] 2026-12-05 **What:** `.fd-layout` and `.fd-media-caption` bottom padding = `max(6rem, var(--fd-caption-band, 0px))`. Browser test: for each built-in layout with `burn` + narration, every `[data-fd-id]`, `[data-fd-node]`, `.fd-axis-label` and legend box ends at or above `height − band`; `media` and Ken Burns images still fill the frame; the caption box of a 2-line cue lies inside the band.
- **REQ:** REQ-CAP-006, REQ-CAP-008 · **Files:** `src/framedown/layouts/templates/layouts.css`, `tests/runtime/test_burned_captions.py`, `tests/runtime/test_mermaid_layout.py` · **Depends on:** T-802 · **Done:** `uv run pytest tests/runtime/test_burned_captions.py tests/runtime/test_mermaid_layout.py`

### T-804 · Unchanged geometry without burned captions [P]
- [x] 2026-12-05 **What:** assert that `captions: on|off` pages carry no `--fd-caption-band` and that the golden frames of the reference fixture pass without regeneration.
- **REQ:** REQ-CAP-007 · **Files:** `tests/golden/test_reference_frames.py`, `tests/unit/compile/test_html.py` · **Depends on:** T-803 · **Done:** `uv run pytest tests/golden tests/unit/compile`

### T-805 · `check` rule FD-W107 [P]
- [x] 2026-12-05 **What:** `caption_findings()` in the browser pass of `check`: elements of narrated scenes (not images/videos) intersecting the band by > 2 px in a `burn` video → `FD-W107` with id, scene, line. Fixture: raw HTML block pinned to the bottom of the frame.
- **REQ:** REQ-CHK-006 · **Files:** `src/framedown/check/__init__.py`, `src/framedown/api.py`, `tests/unit/check/test_rules.py`, `tests/cli/test_check.py`, `tests/runtime/test_overflow.py` · **Depends on:** T-802 · **Done:** `uv run pytest tests/unit/check tests/cli/test_check.py tests/runtime/test_overflow.py`

### T-806 · Docs, skills and specs
- [x] 2026-12-05 **What:** fold the delta into PRD (v1.7), API (§A.2, §A.6, §D.1), technical design (§3.6, ADR-007); `docs/plugins.md` (`--fd-caption-band`), `docs/guide.md` §5 and troubleshooting (`FD-W107`), skill references (`voice.md`, `review.md`, `layouts.md`) and `uv run python tools/build_skills.py`; `CHANGELOG.md` 0.1.1 *Fixed*; versions of both packages to 0.1.1.
- **REQ:** REQ-CAP-005, REQ-CHK-006, REQ-PKG-007 · **Files:** `specs/**`, `docs/**`, `skills/**`, `src/framedown/skills/**`, `CHANGELOG.md`, `pyproject.toml`, `plugins/framedown-kokoro/pyproject.toml` · **Depends on:** T-803, T-805 · **Done:** `uv run pytest tests/unit/test_guide.py tests/unit/test_skill.py tests/unit/test_skill_variants.py tests/unit/test_release.py && uv run python tools/build_skills.py --check`

### T-807 · Phase 8 gate and showcase video
- [x] 2026-12-05 **What:** e2e: render `examples/02-feature-showcase` (`--tts tone`); for the `mermaid`, `line`, `donut` and `split` scenes, seek the compiled page to a time when a 2-line cue is active and assert that no content box (`[data-fd-id]`, `[data-fd-node]`, axis labels, legends; pictures of `media`/Ken Burns excluded) intersects the caption box or the band; `check` reports no `FD-W107`/`FD-W104`. Render the published `docs/videos/showcase.mp4` and cover with Kokoro and review the four scenes by eye. Traceability `--phase 8`; Analyze with 0 critical.
- **REQ:** all Phase 8 MUST · **Files:** `tests/e2e/test_phase8_gate.py`, `docs/videos/showcase.mp4`, `docs/videos/showcase.jpg`, `specs/SHIPPED_PHASE`, `specs/analyze/<date>-phase-8.md` · **Depends on:** T-801…T-806 · **Done:** `uv run pytest -m e2e tests/e2e/test_phase8_gate.py && uv run python tools/traceability.py --phase 8`

## Traceability matrix
| REQ | Tasks | Tests |
| --- | --- | --- |
| REQ-CAP-005 | T-801, T-802 | `unit/compile/test_html.py` |
| REQ-CAP-006 | T-803, T-807 | `runtime/test_burned_captions.py`, `runtime/test_mermaid_layout.py`, `e2e/test_phase8_gate.py` |
| REQ-CAP-007 | T-802, T-804 | `unit/compile/test_html.py`, `golden/test_reference_frames.py` |
| REQ-CAP-008 | T-801, T-803 | `unit/compile/test_html.py`, `runtime/test_burned_captions.py` |
| REQ-CHK-006 | T-805 | `unit/check/test_rules.py`, `cli/test_check.py`, `runtime/test_overflow.py` |

## Execution log
| Date | Tasks | Result | Notes |
| --- | --- | --- | --- |
| 2026-12-05 | T-801 | pass | Centralized caption geometry constants and `caption_band(height)` in `compile/html.py` |
| 2026-12-05 | T-802 | pass | Emit `--fd-caption-band` on narrated scenes when `captions: burn` |
| 2026-12-05 | T-803 | pass | `.fd-layout` and `.fd-media-caption` reserve `--fd-caption-band`; all 11 layouts and tall Mermaid verified in browser |
| 2026-12-05 | T-804 | pass | Reference fixture golden frames pass without regeneration (SSIM >= 0.98) and non-burn videos emit no `--fd-caption-band` |
| 2026-12-05 | T-805 | pass | Added `caption_findings` and shared `render_findings` pass emitting `FD-W107` for elements crossing the burned caption band |
| 2026-12-05 | T-806 | pass | Folded delta into PRD v1.7, API v1.8, technical design; updated docs, skills, CHANGELOG and bumped versions to 0.1.1 |
| 2026-12-05 | T-807 | pass | Phase 8 e2e gate passes (fixed `.fd-kenburns` `FD-W104` false positive); re-rendered `docs/videos/showcase.{mp4,jpg}` with cached Kokoro voices and verified all four scenes by eye; traceability `--phase 8` (142 MUSTs) and Analyze (0 critical) pass |

## Constitution check
Art. 1/2: red test before each fix, REQ markers on every test. Art. 4: band from frame height
only. Art. 5: only T-807 renders (marked `e2e`). Art. 8: delta approved before T-801 starts;
patch release 0.1.1 with a CHANGELOG entry. Art. 9: specs folded in T-806, English only.
