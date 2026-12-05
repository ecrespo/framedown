# framedown — Product Requirements Document

| Field | Value |
| --- | --- |
| Status | Approved (owner pre-approval, 2026-11-28) |
| Version | 1.7 |
| Owner | framedown maintainers |
| Constitution | `specs/constitution.md` v1.1 |
| Related | `specs/api/framedown-api-v1.md`, `specs/technical/framedown-architecture.md`, `specs/data-model/framedown-schema.md` |

## 1. Executive summary

**Write Markdown, render video.** framedown is an open-source Python tool (Apache-2.0) that
turns one Marp-style Markdown file into an MP4, WebM or GIF. The video has in-scene
animation, scene transitions, TTS narration, background music and multilingual subtitles.
People use it through a CLI, AI agents through an MCP server and a bundled agent skill, and CI
pipelines through both. Every frame is produced deterministically by seeking a paused Web
Animations timeline inside headless Chromium and piping the captured frames to ffmpeg.

## 2. Context and problem

### 2.1 Current situation
- Slide tools (Marp, reveal.js) produce decks, not timed videos with narration.
- Code-to-video tools (Remotion, Motion Canvas, HyperFrames) need a JavaScript project or a
  bespoke DSL. Many of them rely on GSAP, whose license forbids competing no-code visual tools.
- Explainer videos made in desktop editors can't be diffed, reviewed in a pull request,
  regenerated in CI or written by an AI agent.

### 2.2 Problem
Nobody offers a text-first, deterministic, permissively licensed path from a Markdown file
to a narrated, subtitled, multilingual video that both humans and AI agents can drive.

### 2.3 Opportunity
Markdown is the lingua franca of developers and LLMs. A Marp-compatible format, a
Python-only toolchain and an MCP surface let an agent go from topic to video with a
verification loop (validate → plan → check → snapshot → render).

## 3. Target users

| Persona | Needs | Main surface |
| --- | --- | --- |
| **Human author** (developer, educator, DevRel) | Write a `.md`, preview it, render a polished MP4 in one command, keep the source in git | CLI, live preview |
| **AI agent** (Claude Code or any MCP client) | Machine-readable spec, schemas, validation with line numbers, snapshots it can look at, a background render with progress | MCP server, agent skill |
| **CI pipeline** | Reproducible renders, stable exit codes, JSON output, a Docker image with pinned Chromium/ffmpeg/fonts | CLI (`--json`), Docker |

## 4. Goals and success metrics

| Goal | Metric | Target |
| --- | --- | --- |
| G1 Markdown → video in one command | The reference fixture renders with `framedown render` and no flags | 28.0 s ± 1 frame, 30 fps, 1920×1080 (Phase 1 gate) |
| G2 Agents produce videos unattended | MCP client test runs `validate → plan → snapshot → render` | Passes with zero human edits (Phase 2 gate) |
| G3 Narration with synchronized captions | Caption cue boundaries vs TTS word timings | ≤ 100 ms deviation (Phase 3 gate) |
| G4 One source, many languages | `tracks` mode output for `es,en,pt` | `ffprobe` shows 3 audio + 3 subtitle streams (Phase 4 gate) |
| G5 Determinism | Two Linux renders of the same `.md` | Identical SHA-256 per frame (Phase 5 gate) |
| G6 Traceable quality | MUST requirements with a passing test that cites them | 100 % at 1.0; Analyze with 0 critical findings (Phase 6 gate) |

## 5. Scope

### 5.1 In scope, by roadmap phase

| Phase | Version | Scope |
| --- | --- | --- |
| 0 | 0.0.1 | Repository, packaging skeleton, CI, `framedown --version` |
| 1 · Core | 0.1 | Format parser, 6 layouts (`title`, `list`, `stat`, `bars`, `code`, `media`), `midnight` theme, WAAPI runtime, screenshot render, MP4/WebM/GIF encode, CLI `validate`/`render`/`snapshot`/`plan`/`schema`/`install`/`doctor` |
| 2 · Agents | 0.2 | MCP server (tools, resources, prompts, background render), English agent skill + `skills install`, `plan` and `check` lint, HyperFrames and standalone HTML exporters, `init`, `list` |
| 2b · Container | 0.2.x | `Dockerfile` and `docker-compose.yml` for the MCP server (streamable HTTP, project volume, non-root, healthcheck) |
| 3 · Audio | 0.3 | TTS plugin protocol, built-in deterministic `tone` engine, `framedown-kokoro` plugin package, `duration: auto`, music with ducking, captions (SRT/VTT, burned), whisper alignment (optional) |
| 4 · Multilingual | 0.4 | `i18n/<lang>.yaml`, `translate` (translator plugins; MCP: the agent translates), voices per language, `sync: longest`, `files` and `tracks` output modes |
| 5 · Quality | 0.5 | BeginFrame deterministic capture on Linux, parallel workers, live preview server, Docker image |
| 6 · 1.0 | 1.0 | Marp import, Marp export, Mermaid diagrams, animated code steps, embedded video, Ken Burns, layouts `line`/`donut`/`mermaid`/`quote`/`split`, plugin docs |
| 7 · Docs | 1.0 | User guide (`docs/guide.md`), example projects under `examples/` (framedown tour, feature showcase, multilingual tracks, Marp deck), agent skills under `skills/` (Claude Code, Claude Desktop with zip, general), README links |
| 8 · Caption safe area | 0.1.1 | Burned captions no longer cover scene content: caption band reserved in narrated scenes, `--fd-caption-band` for layouts, `check` rule `FD-W107`, showcase video rendered again |

### 5.2 Out of scope
- A graphical timeline editor or WYSIWYG authoring.
- GSAP, Lottie or any animation library inside the core (an optional external adapter is allowed).
- Cloud rendering, hosted services, accounts, telemetry.
- GPL TTS engines inside the distribution (they may only exist as external plugins).
- Real-time streaming output; audio-only output.
- Formats other than MP4 (H.264/AAC), MKV, WebM (VP9/Opus) and GIF.

### 5.3 Future considerations
- A GSAP adapter package (`framedown-gsap`), distributed separately.
- Additional cloud TTS and translation plugins (opt-in).
- A WYSIWYG preview editor built on the same `seek` contract.
- Free-threaded CPython builds for in-process parallel encoding.

## 6. Functional requirements

Priority: **MUST** (gate-blocking, needs a test that cites it), **SHOULD**, **COULD**.
Phase: the roadmap phase in which the requirement ships. Every criterion names an observable
outcome. Exact grammars, defaults and error codes are normative in the API spec.

### 6.1 FMT — Markdown video format

| ID | Pri | Ph | Acceptance criterion (EARS) |
| --- | --- | --- | --- |
| REQ-FMT-001 | MUST | 1 | WHEN a front-matter key listed in API §A.2 is omitted, THE SYSTEM SHALL set the documented default value in the loaded `Video` model. |
| REQ-FMT-002 | MUST | 1 | IF the `framedown` key is present with a value other than `1`, THEN THE SYSTEM SHALL fail validation with error `FD-E002` reporting the key's line number. |
| REQ-FMT-003 | MUST | 1 | WHEN `size` is `16:9`, `9:16`, `1:1` or `WxH`, THE SYSTEM SHALL set `width`/`height` to 1920×1080, 1080×1920, 1080×1080 or W×H; IF the value matches none of these or W/H is odd, < 16 or > 7680, THEN THE SYSTEM SHALL fail with `FD-E003`. |
| REQ-FMT-004 | MUST | 1 | THE SYSTEM SHALL split the body into scenes at lines consisting only of `---` that are outside fenced code blocks, so the reference fixture yields exactly 6 scenes. |
| REQ-FMT-005 | MUST | 1 | WHEN the first non-blank line of a scene is an HTML comment of `key: value` pairs separated by commas, THE SYSTEM SHALL parse it into the scene's directives; IF a directive key is unknown, THEN THE SYSTEM SHALL emit warning `FD-W101` with its line. |
| REQ-FMT-006 | MUST | 1 | WHEN a transition value is `<name> [seconds]` with name in `fade, slide, wipe, zoom, cut`, THE SYSTEM SHALL store name and duration (default 0.5 s; `cut` is always 0 s); IF the name is unknown or seconds ≤ 0 (except `cut`), THEN THE SYSTEM SHALL fail with `FD-E004`. |
| REQ-FMT-007 | MUST | 1 | WHEN an enter value is one of `rise, blur, zoom, wipe, none`, THE SYSTEM SHALL store it on the scene or element; IF it is not, THEN THE SYSTEM SHALL fail with `FD-E005`. |
| REQ-FMT-008 | MUST | 1 | WHEN a heading, paragraph, list item or image ends with `{…}` containing `key=value`, `key="value"`, `.class` or `#id` tokens, THE SYSTEM SHALL strip it from the text and store the tokens as the element's attributes. |
| REQ-FMT-009 | MUST | 3 | WHEN a scene contains a `> [!SAY]` or `> [!SAY:<lang>]` blockquote, THE SYSTEM SHALL store its text as the scene's narration (source language or the given language) and SHALL NOT render it on screen. |
| REQ-FMT-010 | MUST | 1 | WHEN a scene contains `![alt](path)` pointing to a PNG, JPEG, WebP, GIF or SVG file, THE SYSTEM SHALL create an image element whose path is resolved relative to the `.md` file. |
| REQ-FMT-011 | MUST | 6 | WHEN a media element points to an MP4, WebM or MOV file, THE SYSTEM SHALL create a video element with attributes `start` (s, default 0), `duration` (s, default scene duration), `muted` (default false) and `loop` (default false). |
| REQ-FMT-012 | MUST | 1 | WHEN a scene with a chart layout (`bars`, `line`, `donut`) contains a table, THE SYSTEM SHALL read its first column as labels and its second as numbers; IF a value of the second column is not numeric, THEN THE SYSTEM SHALL fail with `FD-E006` at that row's line. |
| REQ-FMT-013 | MUST | 6 | WHEN a fenced code block's info string carries `{steps="a-b,c-d,…"}`, THE SYSTEM SHALL store the 1-based inclusive line ranges as ordered steps; IF a range is outside the block, THEN THE SYSTEM SHALL fail with `FD-E007`. |
| REQ-FMT-014 | MUST | 6 | WHEN a fenced block has language `mermaid`, THE SYSTEM SHALL parse it as a flowchart (`graph`/`flowchart` with `TD`, `TB`, `LR`, `RL`, `BT`); IF it uses another diagram type, THEN THE SYSTEM SHALL fail with `FD-E008`. |
| REQ-FMT-015 | MUST | 1 | THE SYSTEM SHALL pass raw HTML blocks and `<style>` elements in a scene through to the compiled page unchanged, except `<script>` elements (see REQ-SEC-004). |
| REQ-FMT-016 | MUST | 1 | WHEN the front matter has a `style` mapping (`background`, `color`, `accent`, `font`, `code_font`, `font_scale`) or a scene has the directives `bg`, `color`, `accent`, `font`, THE SYSTEM SHALL apply them as CSS custom properties that override the theme, at video or scene level. |
| REQ-FMT-017 | MUST | 1 | IF the input fails validation, THEN THE SYSTEM SHALL report every error with file path, 1-based line number, error code and message. |
| REQ-FMT-018 | SHOULD | 1 | IF a front-matter key is unknown, THEN THE SYSTEM SHALL emit warning `FD-W100` naming the closest known key when its similarity ratio is ≥ 0.6. |
| REQ-FMT-019 | MUST | 1 | THE SYSTEM SHALL treat the first `#` heading of a scene as its headline, a `##` heading appearing before it as its kicker, and the remaining blocks as body, in source order. |

### 6.2 PARSE — Loading and models

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-PARSE-001 | MUST | 1 | WHEN `framedown.load(path)` or `framedown.loads(text)` is called on a valid file, THE SYSTEM SHALL return a `Video` model whose `model_dump_json()` re-validates into an equal model. |
| REQ-PARSE-002 | MUST | 1 | THE SYSTEM SHALL produce, per scene, an ordered list of elements of kinds `heading, paragraph, list, code, table, image, video, html, mermaid`, each with its 1-based source line. |
| REQ-PARSE-003 | MUST | 1 | THE SYSTEM SHALL assign scene ids `s1…sN` (or the `id` directive) and element ids `<scene>-e1…` (or `#id` attribute); IF two scenes or two elements of one scene share an id, THEN THE SYSTEM SHALL fail with `FD-E009`. |
| REQ-PARSE-004 | MUST | 1 | WHEN `framedown schema` runs, THE SYSTEM SHALL print the JSON Schema (draft 2020-12) of `Video` generated from the Pydantic models, byte-identical across runs. |
| REQ-PARSE-005 | MUST | 1 | IF the front matter is not valid YAML or not a mapping, THEN THE SYSTEM SHALL fail with `FD-E001` and the line of the YAML error. |

### 6.3 TL — Timeline

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-TL-001 | MUST | 1 | THE SYSTEM SHALL start scene *i* at the sum of the durations of scenes 1…i-1 and SHALL make the total duration equal the sum of all scene durations. |
| REQ-TL-002 | MUST | 1 | THE SYSTEM SHALL quantize every scene start, scene duration and animation time to `round(t · fps) / fps`, and SHALL expose `frames = round(total · fps)`. |
| REQ-TL-003 | MUST | 1 | WHEN scene *i* > 1 has a transition of *d* seconds, THE SYSTEM SHALL animate the incoming scene during [start_i, start_i + d] while keeping scene *i-1* visible beneath until start_i + d, without changing the total duration. |
| REQ-TL-004 | MUST | 1 | IF a transition lasts longer than the incoming or the outgoing scene, THEN THE SYSTEM SHALL clamp it to the shorter scene's duration and emit warning `FD-W201`. |
| REQ-TL-005 | MUST | 1 | THE SYSTEM SHALL schedule element enter animations at `lead + k · stagger` (k = element index, defaults: lead = transition duration · 0.5, stagger = 0.15 s, animation = 0.6 s), use `at=<s>` when given, and SHALL end every enter animation before its scene ends. |
| REQ-TL-006 | MUST | 3 | WHEN a scene's duration is `auto` and it has narration audio of length *a*, THE SYSTEM SHALL set the duration to `a + 0.3 + 0.5` seconds rounded up to a whole frame; IF it has no narration, THEN THE SYSTEM SHALL use the front-matter default duration and emit `FD-W202`. |
| REQ-TL-007 | MUST | 4 | WHILE `sync: longest` is set, THE SYSTEM SHALL give every language's timeline, for each scene, the maximum of that scene's durations across all languages. |
| REQ-TL-008 | MUST | 1 | THE SYSTEM SHALL ignore the transition of the first scene and render it from frame 0 without an incoming animation. |

### 6.4 RT — Browser runtime

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-RT-001 | MUST | 1 | WHEN the compiled page has loaded, THE SYSTEM SHALL expose `window.__fd` with `version` (=1), `duration` (s), `fps`, `frames`, `ready` (a Promise) and `seek(t)`, with values equal to the timeline. |
| REQ-RT-002 | MUST | 1 | WHEN `seek(t)` resolves, THE SYSTEM SHALL have set every animation's `currentTime` so the computed styles depend only on `t`: `seek(a); seek(b)` and a fresh `seek(b)` give identical computed opacity and transform for every animated element. |
| REQ-RT-003 | MUST | 1 | THE SYSTEM's runtime source SHALL contain no call to `Date.now`, `performance.now`, `Math.random`, `requestAnimationFrame`, `setTimeout`, `setInterval` or `.play(`, and every WAAPI animation SHALL be paused right after creation. |
| REQ-RT-004 | MUST | 1 | WHEN seeking to *t*, THE SYSTEM SHALL display exactly the scenes whose visibility interval contains *t* (the current scene, plus the previous one during a transition) and hide all others with `visibility: hidden`. |
| REQ-RT-005 | MUST | 1 | THE SYSTEM SHALL implement the transitions with these computed values at their midpoint: `fade` opacity 0.5; `slide` translateX 50 % of width; `wipe` clip-path inset right 50 %; `zoom` scale 0.9 and opacity 0.5; `cut` no animation. |
| REQ-RT-006 | MUST | 1 | THE SYSTEM SHALL implement enter effects whose element has opacity 0 at the effect start and opacity 1 with identity transform and no filter at its end: `rise` (translateY 40 px), `blur` (filter blur 12 px), `zoom` (scale 0.8), `wipe` (clip-path inset right 100 %). |
| REQ-RT-007 | MUST | 1 | WHEN `seek(t)` changes an image source (video frames, REQ-RND-008), THE SYSTEM SHALL resolve the returned Promise only after every changed image has decoded. |
| REQ-RT-008 | MUST | 1 | THE SYSTEM SHALL resolve `window.__fd.ready` only after `document.fonts.ready` and the decoding of every `<img>` in the page. |

### 6.5 LAY — Layouts and themes

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-LAY-001 | MUST | 1 | THE SYSTEM SHALL ship the layouts `title`, `list`, `stat`, `bars`, `code`, `media`, each rendering the scene's kicker, headline and body into an element marked `data-layout="<name>"`. |
| REQ-LAY-002 | MUST | 6 | THE SYSTEM SHALL ship the layouts `line`, `donut`, `mermaid`, `quote`, `split`. |
| REQ-LAY-003 | MUST | 1 | THE SYSTEM SHALL ship the theme `midnight` as the default; IF the `theme` names no installed theme, THEN THE SYSTEM SHALL fail with `FD-E010` listing the available themes. |
| REQ-LAY-004 | MUST | 1 | IF a scene names a layout that is not installed, THEN THE SYSTEM SHALL fail with `FD-E011` listing the available layouts. |
| REQ-LAY-005 | MUST | 1 | THE SYSTEM SHALL discover extra layouts and themes through the entry-point groups `framedown.layouts` and `framedown.themes`, with built-ins registered the same way. |
| REQ-LAY-006 | MUST | 1 | THE SYSTEM SHALL embed the theme's fonts in the compiled page as `data:` URLs, and every bundled font file SHALL be OFL-licensed and listed in `NOTICE`. |
| REQ-LAY-007 | MUST | 1 | WHEN the layout is `bars`, THE SYSTEM SHALL draw one bar per table row, with width proportional to value / max value, growing from 0 to full width over 0.8 s with a 0.1 s stagger. |
| REQ-LAY-008 | MUST | 6 | WHEN the layout is `line` or `donut`, THE SYSTEM SHALL draw an SVG chart whose stroke is fully revealed 1.2 s after the scene's enter lead. |
| REQ-LAY-009 | MUST | 1 | WHEN the layout is `code`, THE SYSTEM SHALL syntax-highlight the code block by its language with inline styles from the theme's palette. |
| REQ-LAY-010 | COULD | 6 | WHERE a headline's natural width exceeds its box, THE SYSTEM SHALL scale its font size down (min 50 %) so it fits on at most 3 lines. |

### 6.6 RND — Rendering

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-RND-001 | MUST | 1 | WHEN rendering, THE SYSTEM SHALL capture exactly `frames` frames at `t = k / fps` (k = 0…frames-1) at the video's width × height, from Chromium driven by Playwright. |
| REQ-RND-002 | MUST | 1 | WHILE rendering or snapshotting, THE SYSTEM SHALL abort every Chromium request whose scheme is not `file:`, `data:`, `blob:` or `about:`, and SHALL log each aborted URL at warning level. |
| REQ-RND-003 | MUST | 1 | THE SYSTEM SHALL support the screenshot capture path on Linux, macOS and Windows. |
| REQ-RND-004 | MUST | 5 | WHERE the platform is Linux and the BeginFrame path is available, THE SYSTEM SHALL capture frames with `HeadlessExperimental.beginFrame`, and two renders of the same input SHALL yield identical SHA-256 per frame. |
| REQ-RND-005 | MUST | 5 | WHEN `--workers N` (N ≥ 2) is given, THE SYSTEM SHALL split the frame range into N contiguous shards rendered by separate browser processes and concatenate them, so the output has exactly `frames` frames, in order. |
| REQ-RND-006 | MUST | 1 | WHEN `snapshot` is called with times t₁…tₙ, THE SYSTEM SHALL write one PNG of width × height per time, captured at the quantized time. |
| REQ-RND-007 | MUST | 1 | WHILE rendering, THE SYSTEM SHALL emit progress events with `frame`, `frames` and `stage` at least every 5 % of frames and at completion. |
| REQ-RND-008 | MUST | 6 | WHEN a scene contains a video element, THE SYSTEM SHALL pre-extract its frames with ffmpeg at the video fps and show, at time *t*, the frame `floor((t − element_start + start) · fps)` as an `<img>`. |
| REQ-RND-009 | MUST | 2 | WHEN a render is cancelled, THE SYSTEM SHALL stop capturing within 2 s, terminate ffmpeg and delete the partial output file. |

### 6.7 ENC — Encoding

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-ENC-001 | MUST | 1 | WHEN the output ends in `.mp4`, THE SYSTEM SHALL write H.264, `yuv420p`, the video's fps and resolution, and a duration within ±1 frame of the timeline total, as reported by `ffprobe`. |
| REQ-ENC-002 | MUST | 1 | WHEN the output ends in `.webm` or `.gif`, THE SYSTEM SHALL write VP9 (WebM) or an animated GIF with a generated palette, at the video's resolution (GIF: at most 15 fps and 960 px wide by default). |
| REQ-ENC-003 | MUST | 1 | THE SYSTEM SHALL locate ffmpeg from `FRAMEDOWN_FFMPEG`, then `PATH`, then the `imageio-ffmpeg` extra; IF none is found, THEN THE SYSTEM SHALL exit with code 3 and a message naming the install options. |
| REQ-ENC-004 | MUST | 3 | WHEN the video has narration or music, THE SYSTEM SHALL mux one AAC 48 kHz audio stream (Opus for WebM) whose duration is within ±1 frame of the video's. |
| REQ-ENC-005 | MUST | 4 | WHEN the mode is `tracks`, THE SYSTEM SHALL mux one audio and one subtitle stream per language (subtitles `mov_text` in MP4, `subrip` in MKV), each tagged with its ISO 639-2 language code. |
| REQ-ENC-006 | MUST | 1 | IF ffmpeg exits with a non-zero status, THEN THE SYSTEM SHALL exit with code 4 and print the last 20 lines of ffmpeg's stderr. |

### 6.8 AUD — Audio and TTS

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-AUD-001 | MUST | 3 | THE SYSTEM SHALL load TTS engines from the entry-point group `framedown.tts`, each implementing the `TTSEngine` protocol (API §D.4). |
| REQ-AUD-002 | MUST | 3 | THE SYSTEM SHALL ship an offline deterministic engine `tone` that returns identical WAV bytes and word timings for identical input. |
| REQ-AUD-003 | MUST | 3 | WHEN `tts` is `auto`, THE SYSTEM SHALL use the installed non-`tone` engine with the highest `priority` (the separate package `framedown-kokoro` provides `kokoro`); IF narration is present, `auto` is selected and no such engine is installed, THEN THE SYSTEM SHALL exit with code 3 suggesting `pip install framedown-kokoro` or `--tts tone`. |
| REQ-AUD-004 | MUST | 3 | THE SYSTEM SHALL place each scene's narration so it starts 0.3 s after the scene start (±1 audio sample at 48 kHz). |
| REQ-AUD-005 | MUST | 3 | WHEN `music` is set, THE SYSTEM SHALL loop or trim it to the video duration, apply the configured volume (default 0.25), fade it out over the last 1.0 s, and reduce it by ≥ 6 dB while narration is present. |
| REQ-AUD-006 | MUST | 3 | THE SYSTEM SHALL cache synthesized speech under `.framedown/cache/tts/` keyed by SHA-256 of (engine, voice, lang, text, engine version), and SHALL NOT call the engine again for a cached key. |
| REQ-AUD-007 | SHOULD | 3 | WHEN `tts_preview` (MCP) or `framedown voices preview` runs, THE SYSTEM SHALL write a WAV of the given text and return its duration in seconds. |
| REQ-AUD-008 | MUST | 3 | THE SYSTEM's repository SHALL contain the `framedown-kokoro` plugin as a separate distribution (own `pyproject.toml`, entry point `framedown.tts`), and `framedown`'s own dependency closure (all extras) SHALL pass the license gate. |

### 6.9 CAP — Captions

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-CAP-001 | MUST | 3 | THE SYSTEM SHALL build caption cues from word timings, each of ≤ 2 lines of ≤ 42 characters and ≤ 7 s, so that each cue's start and end are within 100 ms of its first word's start and last word's end in the final audio. |
| REQ-CAP-002 | MUST | 3 | WHEN a video has narration, THE SYSTEM SHALL write `<output-stem>.<lang>.srt` and `<output-stem>.<lang>.vtt` next to the output for every output language. |
| REQ-CAP-003 | MUST | 3 | IF the TTS engine returns no word timings, THEN THE SYSTEM SHALL align with faster-whisper WHERE the `captions` extra is installed, and otherwise distribute word times in proportion to character count and emit warning `FD-W301`. |
| REQ-CAP-004 | MUST | 3 | WHEN `captions: burn` is set, THE SYSTEM SHALL draw the active cue in the compiled page in an element `[data-fd-captions]`, whose text at time *t* equals the cue that contains *t*. |
| REQ-CAP-005 | MUST | 8 | WHILE `captions: burn` is set, THE SYSTEM SHALL set the CSS custom property `--fd-caption-band` on every scene that has narration in the output language to `ceil(height × (0.06 + 2 × 1.3 × 0.042 + 0.5 × 0.042 + 0.02))` px (228 px at 1080 px of height), and SHALL NOT set it on scenes without narration. |
| REQ-CAP-006 | MUST | 8 | WHILE `--fd-caption-band` is set on a scene, THE SYSTEM's built-in layouts SHALL lay out every element that carries `data-fd-id` (and every Mermaid node and chart mark inside it) so that its bounding box ends at or above `height − --fd-caption-band`, except images and videos of the `media` layout and Ken Burns images, which keep filling the frame. |
| REQ-CAP-007 | MUST | 8 | WHEN `captions` is `on` or `off`, THE SYSTEM SHALL compile a page whose scene geometry is identical to the one compiled before this change, so the golden frames of the reference fixture stay within SSIM ≥ 0.98 without being regenerated. |
| REQ-CAP-008 | MUST | 8 | THE SYSTEM SHALL draw the burned caption box entirely inside the caption band: for every cue of ≤ 2 lines, the box's top edge SHALL be at or below `height − --fd-caption-band + height × 0.02`. |

### 6.10 I18N — Multilingual

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-I18N-001 | MUST | 4 | WHEN a target language in `languages` lacks a translation for a translatable text (narration, headings, paragraphs, list items, table labels), THE SYSTEM SHALL write it to `i18n/<lang>.yaml` keyed by its element or narration id, with `text: ""` and the source text and hash. |
| REQ-I18N-002 | MUST | 4 | WHEN `translate --to <langs>` runs, THE SYSTEM SHALL fill empty entries and stale machine entries (source hash changed) with the translator's output, and SHALL NOT modify any entry with `origin: human` or whose text differs from its recorded machine output. |
| REQ-I18N-003 | MUST | 4 | WHEN rendering language *L* ≠ source, THE SYSTEM SHALL use the `i18n/<L>.yaml` texts on screen and in narration, the `voices[L]` voice, and the source text for entries that are still empty (with warning `FD-W401`). |
| REQ-I18N-004 | MUST | 4 | WHEN `--mode files` is used, THE SYSTEM SHALL write one video per language named `<stem>.<lang>.<ext>`; WHEN `--mode tracks` is used, THE SYSTEM SHALL write one MP4 or MKV containing all languages. |
| REQ-I18N-005 | MUST | 4 | IF `--mode tracks` is requested for more than one language while `sync` is not `longest`, THEN THE SYSTEM SHALL fail with `FD-E401` before rendering. |
| REQ-I18N-006 | MUST | 4 | THE SYSTEM SHALL load translators from the entry-point group `framedown.translators` and ship a `command` translator (a configured external process speaking JSON on stdin/stdout); through MCP, the connected agent translates without API keys (REQ-MCP-007). |

### 6.11 CHK — Lint

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-CHK-001 | MUST | 2 | WHEN `check` runs, THE SYSTEM SHALL return findings with `code`, `severity` (`error`/`warning`/`info`), `scene`, `line` and `message`, and exit 1 if any error is present (or any warning with `--strict`). |
| REQ-CHK-002 | MUST | 3 | IF a caption cue exceeds 17 characters per second or 2 lines, THEN THE SYSTEM SHALL emit `FD-W302`. |
| REQ-CHK-003 | MUST | 2 | IF a scene shows more than 12 on-screen words, or its narration exceeds `2.5 words/s × duration`, THEN THE SYSTEM SHALL emit `FD-W102` or `FD-W103`. |
| REQ-CHK-004 | MUST | 2 | IF a referenced media file or music file does not exist, THEN THE SYSTEM SHALL report error `FD-E012` with its line. |
| REQ-CHK-005 | SHOULD | 2 | IF, at the end of a scene, an element's content overflows the canvas (scroll box larger than client box by > 2 px), THEN THE SYSTEM SHALL emit `FD-W104` naming the element id. |
| REQ-CHK-006 | MUST | 8 | IF, in a `captions: burn` video, at the end of a narrated scene an element with `data-fd-id` (other than an image or video) has a bounding box that intersects the caption band by more than 2 px, THEN THE SYSTEM SHALL emit warning `FD-W107` naming the element id, its scene and its source line. |

### 6.12 CLI

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-CLI-001 | MUST | 0 | WHEN `framedown --version` runs, THE SYSTEM SHALL print `framedown <version>` to stdout and exit 0. |
| REQ-CLI-002 | MUST | 1 | WHEN `framedown validate FILE` runs, THE SYSTEM SHALL exit 0 for a valid file and 1 otherwise, printing each error as `path:line: error[CODE]: message` on stderr (or a JSON array on stdout with `--json`). |
| REQ-CLI-003 | MUST | 1 | WHEN `framedown render FILE [-o OUT]` runs, THE SYSTEM SHALL write OUT (default `<stem>.mp4`) and exit 0, and SHALL accept `--quality draft|final`, `--workers`, `--lang`, `--mode`, `--tts`, `--fps`, `--size` as documented in API §B. |
| REQ-CLI-004 | MUST | 1 | WHEN `framedown snapshot FILE --at T[,T…]` runs, THE SYSTEM SHALL write `<stem>-<t>.png` per time to `--out-dir` (default `.`) and print their paths. |
| REQ-CLI-005 | MUST | 1 | WHEN `framedown plan FILE --json` runs, THE SYSTEM SHALL print the timeline JSON (API §C.3 `plan` output). |
| REQ-CLI-006 | MUST | 1 | WHEN `framedown install` runs, THE SYSTEM SHALL run `playwright install chromium --only-shell`; WHEN `framedown doctor` runs, THE SYSTEM SHALL report Chromium, ffmpeg and fonts as `ok`/`missing` and exit 0 only if all are `ok`. |
| REQ-CLI-007 | MUST | 2 | THE SYSTEM SHALL provide `check`, `init`, `list layouts|themes|voices`, `export`, and `skills install`. |
| REQ-CLI-008 | MUST | 1 | THE SYSTEM SHALL use the exit codes 0 success, 1 invalid input or failed check, 2 usage error, 3 missing dependency, 4 render/encode failure, 5 security violation, 130 interrupted. |
| REQ-CLI-009 | MUST | 4 | THE SYSTEM SHALL provide `translate --to LANGS` and the `--mode files|tracks` render option. |
| REQ-CLI-010 | MUST | 5 | THE SYSTEM SHALL provide `preview FILE` (see REQ-PRV-001). |
| REQ-CLI-011 | MUST | 6 | THE SYSTEM SHALL provide `import marp FILE`. |
| REQ-CLI-012 | MUST | 5 | WHERE the `tui` extra is installed, WHEN `framedown tui FILE` runs, THE SYSTEM SHALL open a Textual app listing the scenes (start, duration, layout), the `validate` diagnostics, and the actions validate (`v`), snapshot of the selected scene's midpoint (`s`) and render (`r`) with a progress bar fed by REQ-RND-007 events; IF the extra is missing, THEN THE SYSTEM SHALL exit 3 suggesting `pip install "framedown[tui]"`. |
| REQ-CLI-013 | MUST | 1 | WHILE stderr is a TTY and `NO_COLOR` is unset, THE SYSTEM SHALL render diagnostics, tables and progress with Rich; otherwise it SHALL print the plain formats of API §B, and `--json` output SHALL stay a single JSON document on stdout. |

### 6.13 MCP

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-MCP-001 | MUST | 2 | THE SYSTEM SHALL expose the tools `validate, plan, check, snapshot, render, render_status, cancel_render, translate, apply_translations, list_layouts, list_themes, list_voices, tts_preview, export, init`, with input and output JSON schemas as in API §C. |
| REQ-MCP-002 | MUST | 2 | WHEN `render` is called, THE SYSTEM SHALL return a `job_id` within 1 s, run the render in the background, send progress notifications when the client supplies a progress token, and report `queued → running → done/failed/cancelled` through `render_status`. |
| REQ-MCP-003 | MUST | 2 | WHEN `cancel_render` is called on a running job, THE SYSTEM SHALL move it to `cancelled` within 2 s (REQ-RND-009). |
| REQ-MCP-004 | MUST | 2 | THE SYSTEM SHALL expose the resources `framedown://spec`, `framedown://layouts/{name}`, `framedown://themes/{name}`, `framedown://examples/{name}` and the prompts `video_from_topic`, `video_from_document`, `video_from_marp`. |
| REQ-MCP-005 | MUST | 2 | IF a tool receives a path that resolves outside the project root, THEN THE SYSTEM SHALL return a tool error with code `FD-E500` and SHALL NOT read or write the path. |
| REQ-MCP-006 | MUST | 2 | THE SYSTEM SHALL serve MCP over stdio (`framedown mcp`) and streamable HTTP (`framedown mcp --http --port P`). |
| REQ-MCP-007 | MUST | 4 | WHEN `translate` is called through MCP, THE SYSTEM SHALL sync the catalogs and return each language's pending entries `{id, kind, source}`; WHEN `apply_translations` is called, THE SYSTEM SHALL write the given texts as machine entries, never modifying entries protected by REQ-I18N-002. |
| REQ-MCP-008 | MUST | 2 | THE SYSTEM's `plan`, `snapshot` and `render` tools SHALL accept a `lang` argument. |
| REQ-CTR-001 | MUST | 2b | THE SYSTEM SHALL ship a `Dockerfile` whose image contains `framedown[mcp]`, the Chromium headless shell and ffmpeg, runs as a non-root user, and by default starts `framedown mcp --http --host 0.0.0.0 --port 8000 --root /work`. |
| REQ-CTR-002 | MUST | 2b | THE SYSTEM SHALL ship a `docker-compose.yml` with a service `framedown-mcp` that builds that image, publishes port 8000 on `127.0.0.1` only, mounts a host project directory at `/work`, and declares a healthcheck. |
| REQ-CTR-003 | MUST | 2b | WHEN the compose service is up, THE SYSTEM SHALL let an MCP client connected to `http://127.0.0.1:8000/mcp` validate and render a video in the mounted directory, writing the output file into that directory with the host user's ownership preserved through the `UID`/`GID` build arguments (compose variables `FRAMEDOWN_UID`/`FRAMEDOWN_GID`). |
| REQ-CTR-004 | SHOULD | 2b | THE SYSTEM SHALL allow the same image to serve MCP over stdio with `docker run -i --rm -v "$PWD:/work" framedown framedown mcp --root /work`. |
| REQ-CTR-005 | MUST | 2b | IF the container's healthcheck cannot open the MCP port, THEN THE SYSTEM SHALL report the container as unhealthy. |

### 6.14 SKL — Agent skill

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-SKL-001 | MUST | 2 | THE SYSTEM SHALL ship `framedown/skills/framedown/SKILL.md` with YAML frontmatter `name` and `description` (≤ 1024 chars), plus `references/format.md, layouts.md, motion.md, voice.md, review.md` and `references/recipes/` with ≥ 3 recipes. |
| REQ-SKL-002 | MUST | 2 | THE SYSTEM's skill files SHALL cite only `framedown` commands and MCP tool names that exist in the CLI and MCP server. |
| REQ-SKL-003 | MUST | 2 | WHEN `framedown skills install [--dest DIR]` runs, THE SYSTEM SHALL copy the skill to DIR (default `~/.claude/skills/framedown`), leave an identical existing copy unchanged, and refuse to overwrite a modified copy without `--force` (exit 1). |
| REQ-SKL-004 | MUST | 2 | THE SYSTEM's `SKILL.md` SHALL prescribe the loop validate → plan → check → snapshot (mid-scene and each transition) → draft render → final render, and the limits ≤ 12 on-screen words per scene and ~2.5 narration words/s. |
| REQ-SKL-005 | MUST | 7 | THE SYSTEM SHALL ship `skills/claude-code/framedown/`, `skills/claude-desktop/framedown/` and `skills/general/framedown/`, each with a `SKILL.md` whose front matter has `name: framedown` and a `description` of at most 1024 characters, and a `references/` folder byte-identical to the bundled `framedown/skills/framedown/references/`. |
| REQ-SKL-006 | MUST | 7 | Each skill variant SHALL cite only existing CLI commands and options and existing MCP tools, and SHALL prescribe the loop of REQ-SKL-004; the Claude Desktop variant SHALL rely on MCP tools only (no shell command), the general variant on the CLI only with no Claude-specific instruction, and the Claude Code variant SHALL say how to install it. |
| REQ-SKL-007 | MUST | 7 | `skills/claude-desktop/framedown.zip` SHALL contain exactly the files of `skills/claude-desktop/framedown/` under a top-level `framedown/` folder; WHEN `python tools/build_skills.py --check` runs and a variant's references or the zip are out of date, THE SYSTEM SHALL exit 1 naming them. |

### 6.15 EXP — Import and export

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-EXP-001 | MUST | 2 | WHEN `export --format hyperframes` runs, THE SYSTEM SHALL write a directory with an `index.html` HyperFrames composition (one clip per scene, `data-start`/`data-duration` equal to the timeline) and copied assets. |
| REQ-EXP-002 | MUST | 2 | WHEN `export --format html` runs, THE SYSTEM SHALL write a standalone `index.html` that plays the video in a browser with play/pause and a scrubber, using the same `seek` runtime. |
| REQ-EXP-003 | MUST | 6 | WHEN `import marp FILE` runs, THE SYSTEM SHALL convert a Marp deck into framedown format: `marp`/`paginate` keys dropped, `_class`/`_transition`/`_backgroundColor`/`_color` local directives mapped to scene directives, presenter-note comments converted to `> [!SAY]` narration; the output SHALL pass `validate`. |
| REQ-EXP-004 | SHOULD | 6 | WHEN `export --format marp` runs, THE SYSTEM SHALL write a Marp deck with one slide per scene and narration as presenter notes. |
| REQ-EXP-005 | SHOULD | 7 | WHEN `import marp` converts a slide that has presenter notes, THE SYSTEM SHALL give its scene `duration: auto`, so the scene lasts as long as the narration made from the notes. |

### 6.16 PRV — Preview

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-PRV-001 | MUST | 5 | WHERE the `preview` extra is installed, WHEN `framedown preview FILE` runs, THE SYSTEM SHALL serve the compiled page with a scrubber on `127.0.0.1:<port>`, and WHEN the file changes, connected pages SHALL receive a reload event within 1 s. |

### 6.17 PKG — Packaging

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-PKG-001 | MUST | 0 | WHEN the wheel built by `uv build` is installed into a clean virtualenv, THE SYSTEM SHALL provide the console script `framedown`, and `framedown --version` SHALL exit 0. |
| REQ-PKG-002 | MUST | 0 | THE SYSTEM SHALL declare core dependencies markdown-it-py, mdit-py-plugins, pydantic, jinja2, typer, rich, playwright, pyyaml, pygments and the extras `mcp`, `captions`, `ffmpeg`, `preview`, `tui`, `all`. |
| REQ-PKG-003 | MUST | 0 | THE SYSTEM SHALL declare the entry-point groups `framedown.layouts`, `framedown.themes`, `framedown.tts`, `framedown.translators`, `framedown.adapters`. |
| REQ-PKG-004 | MUST | 0 | THE SYSTEM's CI SHALL fail when a resolved dependency (core or extra) has a license outside the allow-list (Apache-2.0, MIT, BSD, ISC, PSF, MPL-2.0, OFL, Unlicense, Zlib, HPND). |
| REQ-PKG-005 | MUST | 5 | THE SYSTEM SHALL ship a `Dockerfile` with pinned Chromium headless shell, ffmpeg and fonts, whose image renders the reference fixture with `docker run`. |
| REQ-PKG-006 | MUST | 0 | THE SYSTEM SHALL provide CI workflows for lint, types, fast tests and slow tests on Linux, and a release workflow using PyPI Trusted Publishing that runs only on a `v*` tag, builds both `framedown` and `framedown-kokoro`, and publishes nothing when the tag differs from either package version. |
| REQ-PKG-007 | MUST | 7 | THE SYSTEM SHALL keep `framedown` and `framedown-kokoro` at the same version, SHALL make the plugin require a `framedown` version not above it, and SHALL have a `CHANGELOG.md` section for that version. |

### 6.18 SEC — Security

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-SEC-001 | MUST | 1 | IF a referenced path (media, music, output, i18n) resolves, after following symlinks, outside the project root (default: the `.md` file's directory, or `[project] root`), THEN THE SYSTEM SHALL fail with `FD-E500` and exit 5. |
| REQ-SEC-002 | MUST | 1 | IF the total duration exceeds `limits.max_duration` (default 1800 s) or the resolution exceeds `limits.max_width × limits.max_height` (default 3840×3840), THEN THE SYSTEM SHALL fail with `FD-E501` before rendering. |
| REQ-SEC-003 | MUST | 3 | IF a TTS or translator plugin declares `cloud = True` and `allow_cloud` is not enabled in `framedown.toml` or with `--allow-cloud`, THEN THE SYSTEM SHALL refuse to use it with `FD-E502`. |
| REQ-SEC-004 | MUST | 1 | WHILE `allow_scripts` is false (default), THE SYSTEM SHALL remove `<script>` elements and `on*=` attributes from raw HTML in scenes and emit warning `FD-W105`. |

### 6.19 DOC — User guide and examples

| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-DOC-001 | MUST | 7 | THE SYSTEM SHALL ship `docs/guide.md` with sections on installing, writing a video, checking it, rendering, narration and captions, several languages, Marp, and the examples; every `framedown <command>` the guide cites SHALL be a CLI command, and every `--option` cited with it SHALL be an option of that command. |
| REQ-DOC-002 | MUST | 7 | Every fenced `markdown` block in `docs/guide.md` that starts with front matter containing `framedown:` SHALL pass `validate` with no errors. |
| REQ-DOC-003 | MUST | 7 | THE SYSTEM SHALL ship `examples/<id>/` projects whose `video.md` passes `validate` and `check` with no errors and references only files inside its own directory, and `examples/README.md` SHALL list every example with the command that renders it. |
| REQ-DOC-004 | MUST | 7 | `examples/01-framedown-tour/video.md` SHALL be a narrated video about using framedown with scenes on installing, writing the `.md`, validating and snapshotting, rendering, captions, languages, and using the framedown skill with an AI agent in Claude Code and in Claude Desktop; its `i18n/es.yaml` SHALL have a current, non-empty text for every translatable element; WHEN it is rendered with `--lang en,es --tts tone`, THE SYSTEM SHALL write one MP4, one SRT and one VTT per language. |
| REQ-DOC-005 | MUST | 7 | `examples/04-marp-deck/deck.md` SHALL be a Marp deck that `framedown import marp` converts into a file that passes `validate`, and `README.md` SHALL link to `docs/guide.md` and `examples/`. |
| REQ-DOC-006 | SHOULD | 7 | THE SYSTEM's examples SHALL together use every built-in layout, code steps, a Mermaid diagram, Ken Burns, burned captions and the `tracks` output mode. |

## 7. Non-functional requirements

| ID | Pri | Ph | Criterion |
| --- | --- | --- | --- |
| REQ-PERF-001 | SHOULD | 1 | THE SYSTEM SHALL load and plan the reference fixture in < 300 ms on the CI runner (excluding interpreter start). |
| REQ-PERF-002 | SHOULD | 1 | THE SYSTEM SHALL render the reference fixture (840 frames, 1080p) with one worker in < 180 s on a 4-vCPU CI runner. |
| REQ-PERF-003 | SHOULD | 5 | WHEN rendering with 4 workers on a machine with ≥ 8 cores, THE SYSTEM SHALL finish in ≤ 50 % of the single-worker wall time. |
| REQ-PERF-004 | MUST | 0 | THE SYSTEM's fast test suite SHALL finish in < 60 s (constitution Art. 5). |

Determinism: constitution Art. 4. Security: Art. 7, REQ-SEC-*. Licensing: Art. 3, REQ-PKG-004.
Observability: structured log records (JSON with `--log-json`) carrying `event`, `stage`,
`scene`, `frame`, plus the progress events of REQ-RND-007.

## 8. Constraints and dependencies

- **Technical:** Python ≥ 3.14, Chromium headless shell from Playwright, ffmpeg ≥ 6 (CI uses the distribution package).
- **Licensing:** all dependencies OSI-licensed and Apache-compatible; Kokoro weights are Apache-2.0 (Kokoro itself lives in the separate `framedown-kokoro` package because its dependencies include GPL espeak-ng and NVIDIA wheels); bundled fonts are Inter and Fira Code (OFL-1.1).
- **External:** Playwright browser download (`framedown install`) and Kokoro model download on first use. Both are outside the render path; the render itself is offline.

## 9. User stories

- As an **author**, I write `video.md` and run `framedown render video.md` to get `video.mp4`.
- As an **author**, I run `framedown snapshot video.md --at 2,6.3` to check a layout without rendering the whole video.
- As an **agent**, I call `validate` and get errors with line numbers I can fix, then `plan` to read the timeline, then `snapshot` to see frames, then `render` and poll `render_status`.
- As an **author**, I add `languages: [es, en, pt]`, run `framedown translate --to en,pt`, review `i18n/en.yaml`, and render one MP4 with three audio and three subtitle tracks.
- As a **CI maintainer**, I run the Docker image and compare frame hashes across commits.

## 10. Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| BeginFrame unavailable through Playwright | Phase 5 gate | Screenshot path with paused animations is already pixel-stable; investigate early; fall back through a Delta Spec |
| Kokoro/torch heavy install, model download | Phase 3 friction | `tone` engine for offline/CI; Kokoro only in `engines` tests |
| Screenshot speed (≈ 50–150 ms/frame) | Long renders | JPEG-free PNG pipe, parallel workers (Phase 5), draft quality |
| Font rendering differences across OSes | Golden tests flaky | Golden PNGs are Linux-only; SSIM tolerance; Docker reference image |
| HyperFrames format drift | Exporter breaks | Exporter isolated behind the adapter protocol; snapshot-tested |

## 11. Constitution check

- Art. 1/2: every requirement here has an ID; tasks and tests will cite them.
- Art. 3: dependencies listed in REQ-PKG-002 are permissive (pyyaml MIT, pygments BSD added to the original list; recorded in the API spec and ADRs).
- Art. 4: REQ-RT-003, REQ-TL-002, REQ-RND-002/004 encode determinism.
- Art. 5: fakes (`tone` engine, `pseudo`/fake translators) keep fast tests offline.
- Art. 7: REQ-SEC-001…004, REQ-MCP-005.
- Art. 8/9: the API spec is the public contract; changes go through `changes/`.

## Change history

| Date | Version | Change |
| --- | --- | --- |
| 2026-12-05 | 1.7 | Delta `changes/2026-11-caption-safe-area` folded: Phase 8, REQ-CAP-005…008 (`--fd-caption-band`), REQ-CHK-006, `FD-W107`. |
| 2026-11-29 | 1.5 | Delta `changes/2026-11-guide-examples` folded: Phase 7 · Docs, REQ-DOC-001…006, REQ-EXP-005, REQ-SKL-005…007. |
| 2026-11-28 | 1.4 | Delta `changes/2026-11-mcp-agent-translation` folded: MCP sampling (deprecated, SEP-2577) replaced by agent translation + `apply_translations`. |
| 2026-11-28 | 1.3 | Delta `changes/2026-11-kokoro-plugin` folded: Kokoro moves to the separate `framedown-kokoro` package; `voice` extra removed; REQ-AUD-008. |
| 2026-11-28 | 1.2 | Delta `changes/2026-11-mcp-container` folded: Phase 2b, REQ-CTR-001…005. |
| 2026-11-28 | 1.1 | Delta `changes/2026-11-cli-tui` folded: rich core dep, `tui` extra, REQ-CLI-012/013. |
| 2026-11-28 | 1.0 | Initial PRD from the approved proposal; owner-approved additions: style overrides (REQ-FMT-016), Python 3.14. |
