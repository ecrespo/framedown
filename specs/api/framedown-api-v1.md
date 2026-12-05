# framedown — API Specification v1

| Field | Value |
| --- | --- |
| Status | Approved (owner pre-approval, 2026-11-28) |
| Version | 1.0 (Markdown format version `framedown: 1`) |
| PRD | `specs/prd/framedown.md` |

framedown exposes four public contracts plus a browser runtime contract. Each one changes
only through a Delta Spec (constitution Art. 8).

- **A.** The Markdown video format
- **B.** The CLI
- **C.** The MCP server (tools, resources, prompts)
- **D.** The Python API and the plugin protocols
- **E.** The `window.__fd` runtime contract

---

## A. Markdown video format

### A.1 File structure

```
file      := [front_matter] scene ( SEP scene )*
front_matter := "---" NL yaml NL "---" NL      ; only at byte 0
SEP       := NL "---" NL                       ; a line equal to "---" (trailing spaces allowed)
                                               ; outside ``` / ~~~ fences
scene     := [directive_comment] block*
```

- Encoding UTF-8; a BOM is ignored; line endings `\n` or `\r\n`.
- An empty scene (only whitespace) is skipped and does not get an id.
- Line numbers in errors are 1-based, relative to the whole file.

### A.2 Front-matter keys

| Key | Type | Default | Phase | Notes |
| --- | --- | --- | --- | --- |
| `framedown` | int | `1` | 1 | Format version. Any other value → `FD-E002`. |
| `title` | str | file stem | 1 | |
| `size` | str | `16:9` | 1 | `16:9`=1920×1080, `9:16`=1080×1920, `1:1`=1080×1080, `WxH` (even, 16–7680). |
| `fps` | int | `30` | 1 | 1–120. |
| `theme` | str | `midnight` | 1 | Installed theme name. |
| `transition` | str | `fade 0.5` | 1 | Default transition (A.4). |
| `duration` | float \| `auto` | `5` | 1 / 3 | Default scene duration in seconds (> 0). |
| `enter` | str | `rise` | 1 | Default enter effect. |
| `style` | mapping | `{}` | 1 | `background`, `color`, `accent`, `font`, `code_font` (CSS values), `font_scale` (float 0.5–2). |
| `voice` | str \| null | `null` | 3 | Voice of the source language. |
| `tts` | str | `auto` | 3 | Engine name (`auto`, `tone`, `kokoro`, plugin). |
| `music` | str \| mapping | `null` | 3 | Path, or `{src, volume=0.25, duck=0.3, fade_out=1.0}`. |
| `captions` | `off` \| `on` \| `burn` | `on` | 3 | `on` writes SRT/VTT; `burn` also draws them in the video and reserves the caption band at the bottom of narrated scenes (see §D.1, `--fd-caption-band`). |
| `lang` | str | `en` | 1 | BCP-47 source language. |
| `languages` | list[str] | `[lang]` | 4 | Output languages. |
| `voices` | mapping lang→str | `{}` | 4 | |
| `sync` | `independent` \| `longest` | `independent` | 4 | |
| `seed` | int | `0` | 1 | Seed for any pseudo-random layout decision. |

Unknown keys → warning `FD-W100` (with a suggestion when similarity ≥ 0.6).

### A.3 Scene directives

`<!-- key: value, key: value -->` as the first non-blank line of a scene. Pairs are split
on commas outside parentheses and quotes; keys are case-sensitive.

| Directive | Value | Default |
| --- | --- | --- |
| `layout` | layout name | `title` if the scene has only headings/paragraphs, `list` if it has a list, `code` if a code block, `bars` if a table, `media` if an image/video; otherwise `title` |
| `duration` | seconds \| `auto` | front matter `duration` |
| `transition` | A.4 | front matter `transition` |
| `enter` | `rise\|blur\|zoom\|wipe\|none` | front matter `enter` |
| `id` | `[a-z][a-z0-9-]*` | `s<n>` |
| `class` | CSS class list | — |
| `bg` | CSS color, gradient, or image path | theme |
| `color`, `accent`, `font` | CSS value | theme / front matter `style` |

Comments whose keys start with `_` (Marp local directives) produce warning `FD-W106`
("use `framedown import marp`") and are otherwise ignored.

### A.4 Transitions and enter effects

```
transition := name [ WS seconds ]      name ∈ {fade, slide, wipe, zoom, cut}
seconds    := decimal > 0              ; default 0.5; cut is always 0
enter      := rise | blur | zoom | wipe | none
```

### A.5 Blocks and elements

| Markdown | Element kind | Notes |
| --- | --- | --- |
| `## text` before the first `#` | heading (role `kicker`) | |
| first `# text` | heading (role `headline`) | |
| other headings | heading (role `body`) | |
| paragraph | paragraph | inline Markdown kept as HTML |
| `-`/`*`/`1.` list | list | items animate one by one |
| fenced code | code | info: `lang {steps="1-3,4-6"}` |
| ```` ```mermaid ```` | mermaid | Phase 6 |
| table | table | chart data in chart layouts |
| `![alt](img.png){attrs}` | image | `kenburns` (Phase 6), `fit=cover\|contain` |
| `![alt](clip.mp4){start=2 duration=4 muted loop}` | video | Phase 6 |
| `> [!SAY]` / `> [!SAY:xx]` | narration | not rendered (Phase 3) |
| other blockquote | paragraph (role `quote`) | |
| raw HTML / `<style>` | html | `<script>`/`on*=` stripped unless `allow_scripts` |

**Element attributes** at the end of a heading, paragraph, list item or right after an image:
`{enter=blur at=1.2 .big #intro}`. Known keys: `enter`, `at` (s from scene start), `id`
(same as `#id`), `class`, `kenburns`, `fit`, `start`, `duration`, `muted`, `loop`, `steps`.
Unknown keys are kept as `data-*` attributes.

#### A.5.1 Mermaid subset (REQ-FMT-014, ADR-008)
- Header: `graph` or `flowchart` followed by `TD`, `TB`, `LR`, `RL` or `BT`.
- Nodes: `A`, `A[text]`, `A(text)`, `A{text}`, `A((text))`, `A([text])`.
- Edges: `-->`, `---`, `-.->`, `==>`; labels `A -->|text| B` or `A -- text --> B`; chains
  `A --> B --> C`. Statements end at a newline or `;`; `%%` starts a comment.
- Any other diagram type, or a statement such as `subgraph`, `classDef`, `class`, `style`,
  `linkStyle`, `click`, fails with `FD-E008` at the statement's line.
- A diagram is limited to 10 000 characters and 100 nodes (`FD-E008`).

#### A.5.2 Code steps on screen (REQ-FMT-013)
The time from the end of the code block's enter to the scene's visible end is split into equal
windows, one per step in order. During a step's window its lines have opacity 1 and the other
lines 0.35 (0.25 s fades). Before the first window all lines are fully visible.

#### A.5.3 Ken Burns (A.5 `kenburns`)
`kenburns` (or `kenburns=in`) scales an image 1 → 1.15, `out` 1.15 → 1, `left`/`right` pans by
5 % at scale 1.15; linear, from the scene start to its visible end.

#### A.5.4 Video attributes (REQ-FMT-011)
`start` and `duration` are seconds ≥ 0 (`duration` > 0); `muted` and `loop` are flags. Invalid
values fail with `FD-E013`. Unless `muted`, the clip's audio is mixed into the soundtrack.

### A.6 Error and warning codes

| Code | Meaning |
| --- | --- |
| FD-E001 | Front matter is not valid YAML or not a mapping |
| FD-E002 | Unsupported `framedown` format version |
| FD-E003 | Invalid `size` |
| FD-E004 | Invalid transition |
| FD-E005 | Invalid enter effect |
| FD-E006 | Non-numeric chart value |
| FD-E007 | Code step range outside the block |
| FD-E008 | Unsupported Mermaid diagram |
| FD-E009 | Duplicate scene or element id |
| FD-E010 | Unknown theme |
| FD-E011 | Unknown layout |
| FD-E012 | Referenced file not found |
| FD-E013 | Invalid value for a front-matter key or directive (type/range) |
| FD-E014 | Malformed directive comment |
| FD-E401 | `tracks` mode with several languages requires `sync: longest` |
| FD-E402 | Translator failed (exit status, invalid JSON, wrong number of texts or timeout) |
| FD-E500 | Path outside the project root |
| FD-E501 | Duration or resolution over the configured limits |
| FD-E502 | Cloud plugin used without opt-in |
| FD-E600 | Missing dependency (Chromium, ffmpeg, optional extra or engine) |
| FD-E601 | Render or encode failure |
| FD-E602 | Render cancelled |
| FD-E603 | Unknown render job id |
| FD-W100 | Unknown front-matter key |
| FD-W101 | Unknown directive key |
| FD-W102 | More than 12 on-screen words in a scene |
| FD-W103 | Narration too long for the scene (> 2.5 words/s) |
| FD-W104 | Content overflows the canvas |
| FD-W105 | Script removed from raw HTML |
| FD-W106 | Marp directive ignored |
| FD-W107 | Content under the burned captions |
| FD-W201 | Transition clamped |
| FD-W202 | `duration: auto` without narration |
| FD-W301 | Word timings estimated without alignment |
| FD-W302 | Caption over 17 CPS or 2 lines |
| FD-W401 | Missing translation, source text used |

Diagnostics render as `path:line: error[FD-E004]: unknown transition 'spin'` (or `warning[...]`).

---

## B. CLI

`framedown [--version] [--log-json] [-v] COMMAND`

| Command | Arguments / options | Output | Phase |
| --- | --- | --- | --- |
| `validate FILE` | `--json` | diagnostics on stderr, or JSON array on stdout | 1 |
| `plan FILE` | `--json`, `--lang L` | human table, or plan JSON (C.3) | 1 |
| `render FILE` | `-o OUT`, `--quality draft\|final`, `--workers N`, `--fps N`, `--size S`, `--lang L[,L…]`, `--mode files\|tracks`, `--tts ENGINE`, `--allow-cloud`, `--json` | output path(s); progress on stderr | 1 (lang/mode 4, tts 3, workers 5) |
| `snapshot FILE` | `--at T[,T…]` (s, or `sN`, `sN.mid`, `sN.in` = scene start, middle, transition middle), `--out-dir D`, `--lang L` | PNG paths | 1 |
| `schema` | `--out FILE` | JSON Schema of `Video` | 1 |
| `install` | | runs `playwright install chromium --only-shell` | 1 |
| `doctor` | `--json` | `chromium: ok`, `ffmpeg: ok`, `fonts: ok` | 1 |
| `check FILE` | `--strict`, `--json`, `--render` (also run browser checks) | findings | 2 |
| `init [DIR]` | `--template NAME`, `--force` | creates `video.md` + `framedown.toml` | 2 |
| `list layouts\|themes\|voices` | `--lang L` (voices), `--json` | names | 2 |
| `export FILE` | `--format hyperframes\|html\|marp`, `-o DIR` | output path | 2 (marp 6) |
| `skills install` | `--dest DIR`, `--force` | installed path | 2 |
| `mcp` | `--http`, `--host`, `--port`, `--root DIR` | runs the MCP server | 2 |
| `translate FILE` | `--to L[,L…]`, `--engine NAME` | updated `i18n/*.yaml` paths | 4 |
| `voices preview` | `--text`, `--voice`, `--lang`, `-o WAV` | WAV path + duration | 3 |
| `preview FILE` | `--port P` (default 8765), `--no-open` | URL | 5 |
| `import marp FILE` | `-o OUT` | converted `.md` path | 6 |
| `tui FILE` | `--lang L` | interactive Textual app (extra `tui`) | 5 |

**Quality presets:** `final` = H.264 CRF 18, preset `medium`; `draft` = half resolution, CRF 28, preset `veryfast`.
**Exit codes:** 0 ok · 1 invalid input / failed check · 2 usage · 3 missing dependency · 4 render/encode failure · 5 security · 130 interrupted.
**Output styling:** Rich on a TTY (unless `NO_COLOR`), plain text otherwise (REQ-CLI-013).
**JSON mode:** stdout carries exactly one JSON document, and logs go to stderr.

---

## C. MCP server

Server name `framedown`; transports stdio (default) and streamable HTTP. Every path argument
is resolved against the configured root (`--root`, default the working directory) and
confined to it (`FD-E500`). Tool errors are returned as MCP tool errors whose text starts with
the error code: `FD-E004: unknown transition 'spin' (video.md:7)`.

### C.1 Common types

```json
Diagnostic = {"code": "FD-E004", "severity": "error|warning|info", "message": "…",
              "file": "video.md", "line": 7, "scene": "s2"}
```

### C.2 Tools

| Tool | Input | Output |
| --- | --- | --- |
| `validate` | `{path?: str, source?: str}` (one required) | `{valid: bool, diagnostics: Diagnostic[], scenes: int, duration: float}` |
| `plan` | `{path?, source?, lang?: str}` | Plan (C.3) |
| `check` | `{path?, source?, strict?: bool=false, render?: bool=false}` | `{ok: bool, findings: Diagnostic[]}` |
| `snapshot` | `{path, at: (number\|str)[], lang?, out_dir?: str=".framedown/snapshots"}` | `{images: [{at: float, path: str}]}`, plus an image content block per frame |
| `render` | `{path, output?: str, quality?: "draft"\|"final"="final", lang?: str, mode?: "files"\|"tracks", workers?: int}` | `{job_id: str, status: "queued"}` |
| `render_status` | `{job_id}` | RenderJob (data model §2.8) |
| `cancel_render` | `{job_id}` | RenderJob |
| `translate` | `{path, to: str[]}` | `{updated: [{lang, path, pending: [{id, kind, source}]}]}` — the agent translates `pending` |
| `apply_translations` | `{path, lang, entries: [{id, text}]}` | `{lang, path, filled: int, kept_human: int, unknown: str[]}` |
| `list_layouts` | `{}` | `{layouts: [{name, description, phase}]}` |
| `list_themes` | `{}` | `{themes: [{name, description}]}` |
| `list_voices` | `{lang?: str, engine?: str}` | `{voices: [{id, lang, engine, gender?}]}` |
| `tts_preview` | `{text, voice?, lang?, engine?}` | `{path: str, duration: float}` |
| `export` | `{path, format: "hyperframes"\|"html"\|"marp", output?: str}` | `{path: str}` |
| `init` | `{dir?: str=".", template?: str="explainer", force?: bool=false}` | `{files: str[]}` |

**Progress semantics:** `render` returns right away. When the request carries a progress
token, the server sends `notifications/progress` with `progress = frames done`,
`total = frames`, `message = stage` (`audio`, `compile`, `capture`, `encode`). `render_status`
can be polled at any time. Jobs are kept in memory for the server's lifetime.

### C.3 Plan output (shared by CLI `plan --json`)

```json
{"title": "…", "width": 1920, "height": 1080, "fps": 30, "duration": 28.0, "frames": 840,
 "lang": "es",
 "scenes": [{"id": "s1", "index": 1, "layout": "title", "start": 0.0, "duration": 4.0,
             "end": 4.0, "start_frame": 0, "end_frame": 120,
             "transition": {"name": "fade", "duration": 0.6, "start": 0.0, "end": 0.0},
             "narration": null,
             "elements": [{"id": "s1-e1", "kind": "heading", "role": "kicker",
                           "enter": "blur", "start": 0.0, "end": 0.6}]}]}
```

### C.4 Resources and prompts

| URI | Content |
| --- | --- |
| `framedown://spec` | Markdown: this section A, plus the JSON Schema |
| `framedown://layouts/{name}` | Markdown: layout description, expected blocks, example scene |
| `framedown://themes/{name}` | Markdown: theme tokens and fonts |
| `framedown://examples/{name}` | A complete example `.md` (`reference_demo`, `explainer`, `narrated`, `multilingual`) |

| Prompt | Arguments | Purpose |
| --- | --- | --- |
| `video_from_topic` | `topic`, `duration_s=60`, `audience`, `lang="en"` | Guide the agent through the skill loop for a topic |
| `video_from_document` | `path`, `duration_s=90`, `lang` | Same, from a document in the root |
| `video_from_marp` | `path` | Import a Marp deck, then refine it |

---

## D. Python API

```python
import framedown

video: framedown.Video = framedown.load("video.md")           # raises FormatError
video = framedown.loads(text, base_dir=Path("."))
diags: list[framedown.Diagnostic] = framedown.validate("video.md")
plan: framedown.Timeline = framedown.plan(video, lang=None)
paths: list[Path] = framedown.snapshot(video, at=[1.0, 2.5], out_dir=Path("shots"))
result: framedown.RenderResult = framedown.render(
    video, output=Path("out.mp4"), quality="final", workers=1,
    langs=None, mode="files", progress=callback, cancel=event)
```

- `FormatError(diagnostics: list[Diagnostic])` is raised for invalid input; `FramedownError`
  is the base class; `DependencyError` (exit 3), `RenderError` (exit 4), `SecurityError` (exit 5).
- `progress(event: ProgressEvent)` receives `{stage, frame, frames, message}`.
- `cancel` is a `threading.Event`; when it is set, `render` raises `RenderCancelled`.

### D.1 Layout plugin (`framedown.layouts`)

```python
class Layout(Protocol):
    name: str
    description: str
    def template(self) -> str: ...                   # Jinja2 source (see context below)
    def css(self) -> str: ...                        # layout CSS, included once per page
    def animations(self, scene: Scene, timing: SceneTiming, video: Video) -> list[AnimationSpec]: ...
# Template context: scene, video, layout, kicker, headline, body (other elements),
# asset(src) -> data URL, highlight(code_block) -> highlighted markup.
# CSS contract: a scene section may carry `--fd-caption-band: <N>px` (burned captions).
# Layouts must keep their content above `height − N`. Layouts whose root uses the built-in
# `.fd-layout` class get this through its bottom padding
# (`max(6rem, var(--fd-caption-band, 0px))`).
```

### D.2 Theme plugin (`framedown.themes`)

```python
class Theme(Protocol):
    name: str
    description: str
    def css(self) -> str: ...                        # must define the --fd-* custom properties
    def fonts(self) -> list[FontFile]: ...           # FontFile(family, weight, style, path); OFL
    def code_style(self) -> dict[str, str]: ...      # Pygments token → CSS color
```

### D.3 Animation spec (shared with the runtime)

```python
class AnimationSpec(BaseModel):
    target: str          # CSS selector inside the scene
    keyframes: list[dict[str, str | float]]
    start: float         # seconds, absolute in the video
    duration: float
    easing: str = "cubic-bezier(.2,.7,.2,1)"
```

### D.4 TTS plugin (`framedown.tts`)

```python
class TTSEngine(Protocol):
    name: str
    version: str
    cloud: bool
    priority: int            # used by `tts: auto` (highest installed wins; default 0)
    def voices(self, lang: str | None = None) -> list[Voice]: ...
    def synthesize(self, text: str, *, voice: str | None, lang: str) -> Speech: ...
# Speech(wav: bytes 48 kHz mono PCM16, duration: float, words: list[WordTiming] | None)
# WordTiming(word: str, start: float, end: float)   # seconds from the start of the clip
```

### D.5 Translator plugin (`framedown.translators`)

```python
class Translator(Protocol):
    name: str
    cloud: bool
    def translate(self, texts: list[str], *, source: str, target: str) -> list[str]: ...
```

`command` translator: `framedown.toml [translate] command = ["my-tool", "--json"]` receives
`{"source": "es", "target": "en", "texts": [...]}` on stdin and must print `{"texts": [...]}`.

### D.6 Adapter plugin (`framedown.adapters`)

```python
class Adapter(Protocol):      # exporters (e.g. hyperframes) and optional animation adapters
    name: str
    kind: Literal["export", "animation"]
    def export(self, video: Video, timeline: Timeline, out: Path) -> Path: ...
```

---

## E. Runtime contract (`window.__fd`)

```ts
interface FramedownRuntime {
  version: 1;
  duration: number;          // seconds, == timeline.duration
  fps: number;
  frames: number;            // round(duration * fps)
  width: number; height: number;
  ready: Promise<void>;      // fonts loaded, images decoded, animations built
  seek(t: number): Promise<void>;   // t quantized to round(t*fps)/fps; idempotent; any order
  frameTime(k: number): number;     // k / fps
}
```

- The page embeds its timeline as `<script type="application/json" id="fd-timeline">`.
- Every animation is created with `element.animate(keyframes, {duration, delay, fill: "both", easing})` and paused immediately; `seek` sets `currentTime = t·1000` (delay holds the absolute start).
- Scene containers are `<section class="fd-scene" data-scene="s1" data-start data-end data-visible-end>`.
- The runtime reads no clock, uses no randomness, makes no network requests.

## Constitution check
Art. 8 covers every section of this document; Art. 4 covers §E; Art. 7 covers §C path
confinement and §A.5 script stripping.

## Change history
| Date | Version | Change |
| --- | --- | --- |
| 2026-12-05 | 1.8 | `captions: burn` reserves the caption band; `--fd-caption-band` in §D.1; `FD-W107` in §A.6 (delta 2026-11-caption-safe-area). |
| 2026-11-28 | 1.7 | A.5.1–A.5.4: Mermaid subset (with size limits), code steps, Ken Burns, video attributes (delta 2026-11-phase-6-clarifications) |
| 2026-11-28 | 1.6 | FD-E402 translator failure (delta 2026-11-translator-errors) |
| 2026-11-28 | 1.5 | MCP `translate` returns pending entries; `apply_translations` (delta 2026-11-mcp-agent-translation) |
| 2026-11-28 | 1.4 | `TTSEngine.priority` (delta 2026-11-kokoro-plugin) |
| 2026-11-28 | 1.3 | Error codes FD-E600…E603 for runtime failures (delta 2026-11-runtime-error-codes) |
| 2026-11-28 | 1.2 | Layout protocol: `css()` and the `video` argument of `animations()` (pre-release correction, matches the implementation) |
| 2026-11-28 | 1.1 | `tui` command, Rich output (delta 2026-11-cli-tui) |
| 2026-11-28 | 1.0 | Initial contract |
