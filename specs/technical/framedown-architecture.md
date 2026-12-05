# framedown — Technical Design

| Field | Value |
| --- | --- |
| Status | Approved (owner pre-approval, 2026-11-28) |
| PRD / API | `specs/prd/framedown.md`, `specs/api/framedown-api-v1.md` |

## 1. Context
framedown is a single Python distribution with a dependency-free JavaScript runtime. It
compiles a Markdown file into a self-contained HTML page whose animations are a paused WAAPI
timeline, captures that page frame by frame in Chromium, and encodes the frames with ffmpeg.

## 2. Technical goals
- Deterministic frames (constitution Art. 4) and offline rendering.
- Pure functions for everything before the browser (parse, timeline, compile), so they can
  be unit- and property-tested without Chromium.
- One `seek(t)` contract shared by render, snapshot, preview and the HTML export.
- Plugins (layouts, themes, TTS, translators, adapters) through entry points.

## 3. Architecture

### 3.1 Pipeline

```
video.md ──parse──▶ Video ──audio──▶ AudioPlan ──timeline──▶ Timeline ──compile──▶ build/index.html
                     │   (TTS per scene/lang,      (frames, starts,        (Jinja layouts + theme CSS
                     │    music, word timings)      transitions)            + runtime.js + JSON timeline)
                     │                                                          │
                     └── check (lint)                       render (Playwright: seek → capture) ──frames──▶ encode (ffmpeg)
                                                                                                      ▲
                                                             audio mix (ffmpeg) + captions (SRT/VTT) ─┘
Side outputs: snapshot (PNG), preview (server + same page), export (hyperframes/html/marp)
```

### 3.2 Modules (`src/framedown/`)

| Module | Responsibility | Depends on |
| --- | --- | --- |
| `spec/` | Pydantic models, enums, diagnostics, error classes, JSON Schema | pydantic |
| `parse/` | front matter, scene splitting, directives, attributes, block → element extraction | spec, markdown-it-py, mdit-py-plugins, pyyaml |
| `timeline/` | scene/element timing, quantization, transitions, `auto` durations, `sync` | spec |
| `layouts/` | built-in layouts (Jinja templates + animation specs), registry | spec, jinja2 |
| `themes/` | built-in `midnight` theme, fonts, registry | spec |
| `compile/` | HTML assembly, CSS variables, asset inlining, code highlighting, script stripping | layouts, themes, timeline, pygments |
| `runtime/` | `fd.js` (the browser runtime), loaded as a package resource | — |
| `render/` | browser session, network guard, capture (screenshot, BeginFrame), workers, snapshot | playwright |
| `encode/` | ffmpeg discovery, command builders, frame pipe, muxing | ffmpeg (subprocess) |
| `audio/` | TTS protocol, `tone` and `kokoro` engines, cache, narration placement, music mix | spec |
| `captions/` | cue building, SRT/VTT, alignment (whisper / proportional), CPS checks | audio |
| `i18n/` | YAML catalog, merge rules, translator protocol, `command` translator | spec, pyyaml |
| `check/` | lint rules (static and in-browser) | parse, timeline, render |
| `export/` | HyperFrames, standalone HTML, Marp export; `importers/marp.py` | compile |
| `preview/` | Starlette app, watchfiles, SSE reload | compile |
| `cli.py` | Typer app → exit codes; Rich console output (TTY) | everything |
| `tui/` | Textual app (`framedown tui`, extra `tui`) | api, rich, textual |
| `mcp/` | FastMCP server, job manager | everything |
| `skills/framedown/` | bundled agent skill (data files) | — |
| `config.py` | `framedown.toml` loading, limits | spec |
| `security.py` | root confinement | — |
| `plugins.py` | entry-point discovery with built-in registration | importlib.metadata |

Imports go downward only: `spec` imports nothing from framedown; `cli`/`mcp` are the only
modules that import `render`, `encode` and `audio` together.

### 3.3 Timeline algorithm
1. `q(t) = round(t·fps)/fps`. Each scene duration is quantized first (minimum 1 frame).
2. `start_1 = 0`, `start_i = start_{i-1} + dur_{i-1}`, so `total = Σ dur_i` exactly in frames.
3. Transition of scene *i* > 1: `d_i = min(d, dur_{i-1}, dur_i)` (warning if clamped).
   Scene *i-1* stays visible until `start_i + d_i`, beneath scene *i* (higher z-index).
4. Element *k* of a scene (in enter order): `start = start_i + (at ?? lead + k·stagger)`,
   with `lead = 0.5·d_i` and `stagger = 0.15`; duration 0.6 s; clamped so `end ≤ scene end`.
5. Narration (Phase 3) begins at `start_i + 0.3`; `auto` = `q⁺(audio + 0.8)`.

### 3.4 WAAPI runtime design
- The compiled page holds every scene as an absolutely positioned `<section>`, plus a JSON
  timeline with one entry per animation: `{sel, keyframes, start, duration, easing}`.
- On load, `fd.js` creates each animation with `el.animate(kf, {duration, delay: start, fill: "both"})`,
  pauses it at once, and builds scene visibility intervals.
- `seek(t)`: quantize; for each scene set `visibility` from its interval; set every animation's
  `currentTime = t·1000`; update video-frame `<img>` sources and burned captions; return a
  Promise that resolves after `img.decode()` of changed images (or at once).
- Because `fill: both` and absolute delays are used, the state depends only on `t`.

### 3.5 Render loop
- **Browser:** `chromium.launch(headless=True)` (Playwright uses `chromium-headless-shell`),
  args `--force-color-profile=srgb --font-render-hinting=none --disable-lcd-text --hide-scrollbars`.
  Viewport = video size, `device_scale_factor = 1`.
- **Network guard:** `context.route("**/*")` aborts anything not `file:`/`data:`/`blob:`/`about:`.
  The page is loaded from `file://<build>/index.html`.
- **Screenshot path (all platforms):** for k in shard: `await seek(k/fps)`, then
  `page.screenshot(type="png")`, write bytes to ffmpeg stdin (`-f image2pipe -c:v png -i -`).
- **BeginFrame path (Linux, Phase 5):** launch with `--enable-begin-frame-control
  --deterministic-mode --run-all-compositor-stages-before-draw`, create the page target with
  `enableBeginFrameControl`, then capture with `HeadlessExperimental.beginFrame({screenshot})`.
  If it isn't available, fall back to screenshots with a logged warning.
- **Workers (Phase 5):** shards `[a_j, b_j)` of the frame range, one process per shard, each
  encoding a segment with identical encoder settings; segments joined with the concat demuxer
  (`-c copy`), then audio/subtitles muxed in a final pass.
- **Progress:** events at every 5 % of a shard's frames, aggregated across shards.
- **Cancel:** a `threading.Event` checked before each frame; on cancel, kill ffmpeg and delete partial files.

### 3.6 Audio, captions and i18n
- TTS per (scene, lang) → `Speech` (WAV + word timings) cached by content hash.
- Narration track: an ffmpeg `adelay`/`amix` graph places each clip at `start_i + 0.3`.
  Music: `aloop`/`atrim`, `volume`, `afade=out`, ducked with `sidechaincompress` keyed by the
  narration track (ratio 8, threshold 0.02 → ≥ 6 dB reduction).
- Cues: words shifted by the clip offset, grouped greedily (≤ 42 chars/line, 2 lines, ≤ 7 s,
  break after `.?!,;:`), cue = [first.start, last.end].
- Caption band (Phase 8): `compile.html` owns the geometry constants (`CAPTION_BOTTOM`,
  `CAPTION_FONT`, `CAPTION_LINE`, `CAPTION_PAD`, `CAPTION_GAP`) and computes `caption_band(height)`
  so `.fd-captions` and `--fd-caption-band` stay in lockstep. On `captions: burn` videos,
  narrated scenes expose `--fd-caption-band` on `<section>`, and `.fd-layout` / `.fd-media-caption`
  pad above it.
- i18n: `Video` → catalog of translatable ids → `i18n/<lang>.yaml`; rendering a language
  applies the catalog to a deep copy of the `Video` before audio/timeline.

### 3.7 Plugin loading
`plugins.load(group)` = built-ins (registered by name through entry points in our own
`pyproject.toml`) + third-party `importlib.metadata.entry_points(group=…)`. Name clashes:
first-party wins, and a warning is logged.

### 3.8 Container (Phase 2b)
Multi-stage build on `python:3.14-slim`. The builder stage installs the locked environment
(`uv sync --locked --no-dev --extra mcp --no-editable`) into `/opt/venv`; the runtime stage
copies it, installs `ffmpeg` and the Chromium headless shell with its system libraries
(`playwright install --with-deps chromium --only-shell`, browsers in `/opt/ms-playwright`),
creates user `framedown` (`UID`/`GID` build args, default 1000) and works in `/work`.
Default command: `framedown mcp --http --host 0.0.0.0 --port 8000 --root /work`; the compose
file publishes the port on `127.0.0.1` only (the HTTP transport has no authentication) and a
Python socket probe is the healthcheck. Delta `changes/2026-11-mcp-container`.

## 4. Design decisions (ADRs)

### ADR-001 WAAPI instead of GSAP
**Decision:** core animations use the Web Animations API, created paused and driven by `currentTime`.
**Why:** WAAPI is a browser standard with no license terms. GSAP's "no-charge" license forbids
using it in tools that compete with Webflow's visual builders, and framedown is one such tool.
WAAPI's `fill: both` + `currentTime` gives exact random-access seeking.
**Consequence:** no timeline helpers; we build keyframes in Python. GSAP may live in an
external `framedown.adapters` package.

### ADR-002 Playwright instead of Puppeteer
**Decision:** Playwright for Python.
**Why:** the whole toolchain stays Python (no Node), `playwright install chromium --only-shell`
fetches a pinned headless shell, and CDP sessions are still reachable for BeginFrame.
**Consequence:** browser version tied to the Playwright version; Docker pins both.

### ADR-003 ffmpeg as a subprocess
**Decision:** call the ffmpeg binary (system or `imageio-ffmpeg`), never link libav.
**Why:** no LGPL/GPL linkage in our distribution, robust codec coverage, frames piped through
stdin with no intermediate files.
**Consequence:** we validate the binary's presence (`doctor`, exit 3) and parse stderr on failure.

### ADR-004 Kokoro as the recommended TTS, in a separate package
**Decision:** Kokoro (Apache-2.0 code and weights) is the recommended engine and ships as the
separate distribution `framedown-kokoro` (`plugins/framedown-kokoro/`); framedown ships only the
TTS protocol and the deterministic `tone` engine. `auto` picks the highest-`priority` installed engine.
**Why:** good multilingual quality, local; but its dependency closure includes espeak-ng
(GPL-3.0, via `espeakng-loader`) and NVIDIA proprietary wheels (via `torch`), which Art. 3 keeps
out of framedown. Piper (GPL) likewise can only be an external plugin.
**Consequence:** framedown stays GPL-free; users opt in with `pip install framedown-kokoro`.
Kokoro tests are marked `engines`. (Delta `changes/2026-11-kokoro-plugin`.)

### ADR-005 Apache-2.0
**Decision:** Apache-2.0 with `NOTICE`.
**Why:** patent grant, compatible with every permissive dependency, embeddable in commercial tools.

### ADR-006 pyyaml and pygments as core dependencies
**Decision:** add pyyaml (MIT) for front matter / i18n YAML and pygments (BSD-2) for code highlighting.
**Why:** markdown-it-py returns raw front-matter text; code scenes need highlighting; both are
small, pure-Python-compatible and permissively licensed.

### ADR-007 Captions burned by the runtime, not by ffmpeg
**Decision:** `captions: burn` draws cues as DOM in the compiled page.
**Why:** deterministic, styled by the theme, no dependency on ffmpeg's libass build.
**Consequence:** because captions are DOM above the scenes, the compiler owns a *caption band*
and exposes it to layouts through `--fd-caption-band`; `check --render` verifies that content
stays above it (`FD-W107`).

### ADR-008 Mermaid subset rendered in Python
**Decision:** framedown parses Mermaid flowcharts itself and lays them out as layered SVG,
instead of bundling mermaid.js.
**Why:** keeps the runtime small and dependency-free and gives per-node enter animations;
the supported subset is documented (A.5) and anything else fails with `FD-E008`.

## 5. Conventions
- `src/` layout, `from __future__ import annotations` not needed (3.14).
- Errors: `FramedownError` → `FormatError` (diagnostics), `DependencyError`, `RenderError`,
  `RenderCancelled`, `SecurityError`; the CLI maps them to exit codes 1/3/4/130/5.
- Logging: stdlib `logging` under `framedown.*`; `--log-json` installs a JSON formatter.

## 6. Security
- Root confinement (`security.confine(path, root)` uses `Path.resolve(strict=False)` and `is_relative_to`).
- Chromium network guard (§3.5); `<script>` / `on*=` stripping (REQ-SEC-004).
- MCP server: root = `--root` or cwd; limits from `framedown.toml [limits]`.
- Cloud plugins need `allow_cloud`. No secrets are stored; plugins read their own env vars.

## 7. Observability
Structured events `{event, stage, scene?, frame?, frames?, elapsed_ms}`; progress callbacks
(CLI: stderr progress line; MCP: progress notifications; JSON logs with `--log-json`).

## 8. Testing strategy
The test layers come from the project brief (unit, property, snapshot, runtime, golden,
media, captions, CLI, MCP, skill, e2e). Browser tests share a session-scoped Playwright
browser fixture. Golden PNGs live in `tests/fixtures/golden/` and are compared with an SSIM
implemented in NumPy (≥ 0.98). Media tests use `ffprobe -print_format json`.
Markers: `slow` (browser/ffmpeg heavy), `engines` (real TTS/whisper), `e2e` (phase gates),
`req(id)` (traceability). `tools/traceability.py` cross-checks PRD MUSTs against the collected
`req` markers.

## 9. Rollout and compatibility
SemVer from 0.0.1; format version `framedown: 1` stays stable through 1.x.

## 10. Open questions
- Can Playwright expose a BeginFrame-controlled target? To be checked at the start of Phase 5 (risk in PRD §10).

## Constitution check
Art. 3 (ADR-001/003/004/006), Art. 4 (§3.4–3.5), Art. 5 (fakes, markers), Art. 7 (§6).
