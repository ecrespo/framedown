# Tasks — framedown Phase 1 · Core

Conventions as in Phase 0. Test paths mirror modules (`tests/unit/parse/…`, `tests/runtime/…`).

### T-101 · Spec models, diagnostics, errors
- [x] 2026-11-28 **What:** `spec/models.py` (Video, Scene, Element, Transition, Style, Music, Narration, Timeline models, Diagnostic), `spec/errors.py`.
- **REQ:** REQ-FMT-001 (defaults), REQ-PARSE-001 (round trip)
- **Files:** `src/framedown/spec/*`, `tests/unit/spec/test_models.py`
- **Depends:** T-001 · **Done:** `uv run pytest tests/unit/spec`

### T-102 · Front matter
- [x] 2026-11-28 **What:** YAML front matter → validated settings, with defaults, size parsing, version check, line-numbered errors, unknown-key warnings.
- **REQ:** REQ-FMT-001, 002, 003, 018, REQ-PARSE-005, REQ-FMT-017
- **Files:** `src/framedown/parse/frontmatter.py`, `tests/unit/parse/test_frontmatter.py`
- **Depends:** T-101 · **Done:** `uv run pytest tests/unit/parse/test_frontmatter.py`

### T-103 · Scene splitting [P]
- [x] 2026-11-28 **What:** split on `---` outside fences, keeping each scene's first line number.
- **REQ:** REQ-FMT-004
- **Files:** `src/framedown/parse/scenes.py`, `tests/unit/parse/test_scenes.py`, `tests/property/test_scene_split.py`
- **Depends:** T-101 · **Done:** `uv run pytest tests/unit/parse/test_scenes.py tests/property/test_scene_split.py`

### T-104 · Directives, transitions, enter effects [P]
- [x] 2026-11-28 **What:** directive comment parsing; transition/enter grammars; Marp `_` directives warning.
- **REQ:** REQ-FMT-005, 006, 007
- **Files:** `src/framedown/parse/directives.py`, `tests/unit/parse/test_directives.py`
- **Depends:** T-101 · **Done:** `uv run pytest tests/unit/parse/test_directives.py`

### T-105 · Element extraction and attributes
- [x] 2026-11-28 **What:** markdown-it token walk → elements (heading roles, paragraphs, lists, code, tables, images, html), trailing `{…}` attributes, image attrs, layout inference.
- **REQ:** REQ-PARSE-002, REQ-FMT-008, 010, 015, 019
- **Files:** `src/framedown/parse/attrs.py`, `src/framedown/parse/elements.py`, tests in `tests/unit/parse/`
- **Depends:** T-103, T-104 · **Done:** `uv run pytest tests/unit/parse/test_elements.py tests/unit/parse/test_attrs.py`

### T-106 · Loader: ids, tables, styles, `load`/`loads`
- [x] 2026-11-28 **What:** assemble `Video`; ids and duplicates; chart table validation; style overrides; aggregate diagnostics; `FormatError`.
- **REQ:** REQ-PARSE-001, 003, REQ-FMT-012, 016, 017
- **Files:** `src/framedown/parse/loader.py`, `tests/unit/parse/test_loader.py`
- **Depends:** T-102, T-105 · **Done:** `uv run pytest tests/unit/parse/test_loader.py`

### T-107 · JSON Schema [P]
- [x] 2026-11-28 **What:** `spec/schema.py` + syrupy snapshot of the schema; byte-stable output.
- **REQ:** REQ-PARSE-004
- **Files:** `src/framedown/spec/schema.py`, `tests/snapshot/test_schema.py`
- **Depends:** T-101 · **Done:** `uv run pytest tests/snapshot/test_schema.py`

### T-108 · Timeline: scenes and transitions
- [x] 2026-11-28 **What:** quantization, scene starts, transition windows/clamping, first-scene rule; hypothesis invariants.
- **REQ:** REQ-TL-001, 002, 003, 004, 008
- **Files:** `src/framedown/timeline/build.py`, `tests/unit/timeline/test_build.py`, `tests/property/test_timeline.py`
- **Depends:** T-106 · **Done:** `uv run pytest tests/unit/timeline tests/property/test_timeline.py`

### T-109 · Timeline: element scheduling
- [x] 2026-11-28 **What:** enter schedule (lead, stagger, `at`), clamping, `ElementTiming` + enter `AnimationSpec`s.
- **REQ:** REQ-TL-005, REQ-RT-006 (keyframes)
- **Files:** `src/framedown/timeline/elements.py`, `src/framedown/timeline/effects.py`, `tests/unit/timeline/test_elements.py`
- **Depends:** T-108 · **Done:** `uv run pytest tests/unit/timeline/test_elements.py`

### T-110 · Plugins, `midnight` theme, fonts
- [x] 2026-11-28 **What:** entry-point registry; `midnight` theme CSS tokens; Inter + Fira Code (OFL) bundled; `NOTICE` updated.
- **REQ:** REQ-LAY-003, 005, 006
- **Files:** `src/framedown/plugins.py`, `src/framedown/themes/*`, `tests/unit/test_plugins.py`, `tests/unit/themes/test_midnight.py`
- **Depends:** T-101 · **Done:** `uv run pytest tests/unit/test_plugins.py tests/unit/themes`

### T-111 · Layouts (6)
- [x] 2026-11-28 **What:** `title`, `list`, `stat`, `bars`, `code`, `media` Jinja templates + layout animations (bars growth, list items); code highlighting.
- **REQ:** REQ-LAY-001, 004, 007, 009
- **Files:** `src/framedown/layouts/*`, `tests/unit/layouts/test_layouts.py`
- **Depends:** T-109, T-110 · **Done:** `uv run pytest tests/unit/layouts`

### T-112 · Compiler
- [x] 2026-11-28 **What:** `compile_video(video, timeline) -> Build` writing a self-contained `index.html` (inline CSS/fonts/runtime/timeline JSON, images as `data:` URLs); CSS variables from style overrides; script stripping.
- **REQ:** REQ-FMT-015, 016, REQ-SEC-004, REQ-LAY-006
- **Files:** `src/framedown/compile/*`, `tests/unit/compile/test_html.py`, `tests/snapshot/test_compiled_html.py`
- **Depends:** T-111 · **Done:** `uv run pytest tests/unit/compile tests/snapshot/test_compiled_html.py`

### T-113 · WAAPI runtime
- [x] 2026-11-28 **What:** `runtime/fd.js` implementing contract E; Playwright runtime tests on fixture pages.
- **REQ:** REQ-RT-001…008
- **Files:** `src/framedown/runtime/fd.js`, `tests/runtime/test_runtime.py`
- **Depends:** T-112 · **Done:** `uv run pytest tests/runtime`

### T-114 · Security and config [P]
- [x] 2026-11-28 **What:** `security.confine`, `config.load_config` (`framedown.toml`), limits check.
- **REQ:** REQ-SEC-001, REQ-SEC-002
- **Files:** `src/framedown/security.py`, `src/framedown/config.py`, `tests/unit/test_security.py`, `tests/unit/test_config.py`
- **Depends:** T-101 · **Done:** `uv run pytest tests/unit/test_security.py tests/unit/test_config.py`

### T-115 · Render session and capture
- [x] 2026-11-28 **What:** browser session with network guard, screenshot capture of frame ranges, progress events, cancel event.
- **REQ:** REQ-RND-001, 002, 003, 007
- **Files:** `src/framedown/render/*`, `tests/runtime/test_render_session.py`
- **Depends:** T-113 · **Done:** `uv run pytest tests/runtime/test_render_session.py` (includes `test_missing_browser_raises_dependency_error`, Analyze A-02)

### T-116 · Snapshot [P]
- [x] 2026-11-28 **What:** PNG snapshots at times and scene aliases (`s2.mid`, `s3.in`).
- **REQ:** REQ-RND-006
- **Files:** `src/framedown/render/snapshot.py`, `tests/runtime/test_snapshot.py`
- **Depends:** T-115 · **Done:** `uv run pytest tests/runtime/test_snapshot.py`

### T-117 · Encoder
- [x] 2026-11-28 **What:** ffmpeg discovery, MP4/WebM/GIF command builders, frame pipe writer, failure handling.
- **REQ:** REQ-ENC-001, 002, 003, 006
- **Files:** `src/framedown/encode/*`, `tests/unit/encode/test_ffmpeg.py`, `tests/media/test_encode.py`
- **Depends:** T-101 · **Done:** `uv run pytest tests/unit/encode tests/media/test_encode.py`

### T-118 · Python API
- [x] 2026-11-28 **What:** `framedown.load/loads/validate/plan/snapshot/render` orchestrating the pipeline.
- **REQ:** REQ-PARSE-001, REQ-RND-001, REQ-SEC-001, REQ-SEC-002
- **Files:** `src/framedown/api.py`, `src/framedown/__init__.py`, `tests/unit/test_api.py`
- **Depends:** T-114, T-115, T-117 · **Done:** `uv run pytest tests/unit/test_api.py`

### T-119 · CLI commands and exit codes
- [x] 2026-11-28 **What:** `validate`, `plan`, `render`, `snapshot`, `schema`, `install`, `doctor`; exception → exit-code mapping.
- **REQ:** REQ-CLI-002…006, 008, REQ-CLI-013
- **Files:** `src/framedown/cli.py`, `tests/cli/test_commands.py`
- **Depends:** T-118 · **Done:** `uv run pytest tests/cli` (includes `test_missing_browser_exit_3`, Analyze A-02)

### T-120 · Golden frames
- [x] 2026-11-28 **What:** NumPy SSIM helper; golden PNGs of the reference fixture at chosen times; SSIM ≥ 0.98; render twice and compare.
- **REQ:** constitution Art. 4, REQ-RT-002
- **Files:** `tests/golden/test_reference_frames.py`, `tests/fixtures/golden/*.png`, `tests/helpers/ssim.py`
- **Depends:** T-116 · **Done:** `uv run pytest tests/golden`

### T-121 · Phase 1 gate
- [x] 2026-11-28 **What:** e2e render of `tests/fixtures/reference_demo.md` checked with ffprobe.
- **REQ:** REQ-ENC-001, REQ-RND-001, REQ-CLI-003
- **Files:** `tests/e2e/test_phase1_gate.py`, `tests/fixtures/reference_demo.md`
- **Depends:** T-119 · **Done:** `uv run pytest -m e2e tests/e2e/test_phase1_gate.py`

### T-122 · Performance checks [P]
- [x] 2026-11-28 **What:** timing tests for load+plan (< 300 ms) and render throughput (slow marker, < 180 s).
- **REQ:** REQ-PERF-001, REQ-PERF-002
- **Files:** `tests/perf/test_perf.py`
- **Depends:** T-121 · **Done:** `uv run pytest -m slow tests/perf`

## Traceability matrix

| REQ | Tasks | Tests (node ids in `tests/`) |
| --- | --- | --- |
| REQ-FMT-001 | T-101, T-102 | `unit/spec/test_models.py`, `unit/parse/test_frontmatter.py::test_defaults_*` |
| REQ-FMT-002 | T-102 | `unit/parse/test_frontmatter.py::test_unsupported_version_*` |
| REQ-FMT-003 | T-102 | `unit/parse/test_frontmatter.py::test_size_*` |
| REQ-FMT-004 | T-103 | `unit/parse/test_scenes.py`, `property/test_scene_split.py` |
| REQ-FMT-005 | T-104 | `unit/parse/test_directives.py::test_directive_*` |
| REQ-FMT-006 | T-104 | `unit/parse/test_directives.py::test_transition_*` |
| REQ-FMT-007 | T-104 | `unit/parse/test_directives.py::test_enter_*` |
| REQ-FMT-008 | T-105 | `unit/parse/test_attrs.py` |
| REQ-FMT-010 | T-105 | `unit/parse/test_elements.py::test_image_*` |
| REQ-FMT-012 | T-106 | `unit/parse/test_loader.py::test_chart_table_*` |
| REQ-FMT-015 | T-105, T-112 | `unit/parse/test_elements.py::test_raw_html_*`, `unit/compile/test_html.py::test_raw_html_*` |
| REQ-FMT-016 | T-106, T-112 | `unit/parse/test_loader.py::test_style_*`, `unit/compile/test_html.py::test_style_*` |
| REQ-FMT-017 | T-102, T-106 | `unit/parse/test_loader.py::test_errors_have_lines` |
| REQ-FMT-018 | T-102 | `unit/parse/test_frontmatter.py::test_unknown_key_*` |
| REQ-FMT-019 | T-105 | `unit/parse/test_elements.py::test_roles_*` |
| REQ-PARSE-001 | T-101, T-106, T-118 | `unit/spec/test_models.py::test_round_trip`, `unit/parse/test_loader.py::test_reference_*` |
| REQ-PARSE-002 | T-105 | `unit/parse/test_elements.py` |
| REQ-PARSE-003 | T-106 | `unit/parse/test_loader.py::test_ids_*` |
| REQ-PARSE-004 | T-107, T-119 | `snapshot/test_schema.py`, `cli/test_commands.py::test_schema_*` |
| REQ-PARSE-005 | T-102 | `unit/parse/test_frontmatter.py::test_invalid_yaml_*` |
| REQ-TL-001…004, 008 | T-108 | `unit/timeline/test_build.py`, `property/test_timeline.py` |
| REQ-TL-005 | T-109 | `unit/timeline/test_elements.py` |
| REQ-RT-001…008 | T-113 | `runtime/test_runtime.py` |
| REQ-LAY-001, 004, 007, 009 | T-111 | `unit/layouts/test_layouts.py` |
| REQ-LAY-003, 005, 006 | T-110, T-112 | `unit/test_plugins.py`, `unit/themes/test_midnight.py` |
| REQ-RND-001, 002, 003, 007 | T-115 | `runtime/test_render_session.py` |
| REQ-RND-006 | T-116 | `runtime/test_snapshot.py` |
| REQ-ENC-001, 002, 003, 006 | T-117, T-121 | `unit/encode/test_ffmpeg.py`, `media/test_encode.py`, `e2e/test_phase1_gate.py` |
| REQ-CLI-002…006, 008, 013 | T-119 | `cli/test_commands.py` |
| REQ-SEC-001, 002 | T-114, T-118 | `unit/test_security.py`, `unit/test_config.py`, `unit/test_api.py` |
| REQ-SEC-004 | T-112 | `unit/compile/test_html.py::test_scripts_stripped` |
| REQ-PERF-001, 002 | T-122 | `perf/test_perf.py` |

## Execution log
| Date | Task | Note |
| --- | --- | --- |
| 2026-11-28 | T-101 | red d2f6bb2 → green aaceac5 |
| 2026-11-28 | T-102 | red 0951bb2 → green 6c1b2b8; YAML 1.1 sexagesimal (`16:9` → 969) found later: red 9cc7f71 → fix 02e3a7a (custom SafeLoader) |
| 2026-11-28 | T-103 | red 4905b26 → green 14c5c5b |
| 2026-11-28 | T-104 | red 4c76eb8 → green 58eecc4 |
| 2026-11-28 | T-105 | red 2b832ce → green 550bfbc |
| 2026-11-28 | T-106 | red 5e99d02 → green 12db3b9 |
| 2026-11-28 | T-107 | red 39f48d2 → green 2ca6d0a |
| 2026-11-28 | T-108 | red ffd8e90 → green 7294a9c |
| 2026-11-28 | T-109 | red c19eca1 → green 942d3cf |
| 2026-11-28 | T-110 | red ecc70db → green 35d6713 |
| 2026-11-28 | T-111 | red f905923 → green 9ec7484 |
| 2026-11-28 | T-112 | red d4c2312 → green 74c9de4; pre-commit hooks were not installed until here, lint debt fixed in the same commit |
| 2026-11-28 | T-113 | red 56dbe01 → green 8bd3f28; test expectations corrected (quantized stagger, computed identity values) |
| 2026-11-28 | T-114 | red ce06e6c → green e5fea2e |
| 2026-11-28 | T-115 | red e3990d0 → green 89012ea; Playwright sync API runs in a worker thread (`in_thread`) |
| 2026-11-28 | T-116 | red 225ee8d → green dffea15 |
| 2026-11-28 | T-117 | red c1c505b → green d3e99cb |
| 2026-11-28 | T-118 | red fe19cb3 → green 526e46f |
| 2026-11-28 | T-119 | red b42265c → green 8721d7c; test slice comparison corrected; `FRAMEDOWN_CHROMIUM` override added |
| 2026-11-28 | T-120 | red 79c9710 → green fbbcc7b; 8 golden PNGs at 960×540 (924 KB), reviewed visually |
| 2026-11-28 | T-121 | red 56f9338 → green 8310776; gate: 840 frames, 28.0 s, 1920×1080, 30 fps, H.264 yuv420p |
| 2026-11-28 | T-122 | reference render 134 s (budget 180 s); load+plan < 300 ms |
| 2026-11-28 | Gate | `tools/traceability.py --phase 1`: 66 MUST requirements traced; `specs/SHIPPED_PHASE` = 1 |
