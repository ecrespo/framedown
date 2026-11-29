# framedown — Data Model

| Field | Value |
| --- | --- |
| Status | Approved (owner pre-approval, 2026-11-28) |
| Source of truth | `src/framedown/spec/models.py` (Pydantic 2); JSON Schema via `framedown schema` |

## 1. Overview

```
Video 1─* Scene 1─* Element
  │         ├─ Directive values (layout, duration, transition, enter, style …)
  │         └─ Narration *  (per language)
  └─ Style, languages, voices, music
Timeline 1─* SceneTiming 1─* ElementTiming / AnimationSpec
RenderJob (MCP)          CaptionCue (per language)          I18nEntry (per language file)
```

All models are frozen (`model_config = ConfigDict(frozen=True, extra="forbid")`) except
`RenderJob`. Times are `float` seconds, already quantized by the timeline.

## 2. Models

### 2.1 `Video`
| Field | Type | Default | Rule |
| --- | --- | --- | --- |
| `version` | `Literal[1]` | 1 | FD-E002 |
| `title` | str | file stem | |
| `width`, `height` | int | 1920, 1080 | even, 16–7680 (FD-E003) |
| `fps` | int | 30 | 1–120 |
| `theme` | str | `midnight` | must be installed (checked at compile, FD-E010) |
| `transition` | `Transition` | fade 0.5 | |
| `duration` | float \| `"auto"` | 5.0 | > 0 |
| `enter` | `Enter` | rise | |
| `style` | `Style` | empty | |
| `lang` | str | `en` | BCP-47 `^[a-z]{2,3}(-[A-Za-z0-9]+)*$` |
| `languages` | list[str] | `[lang]` | lang always included first |
| `voice` | str \| None | None | |
| `voices` | dict[str, str] | {} | |
| `tts` | str | `auto` | |
| `music` | `Music` \| None | None | |
| `captions` | `off`\|`on`\|`burn` | `on` | |
| `sync` | `independent`\|`longest` | `independent` | |
| `seed` | int | 0 | |
| `scenes` | list[`Scene`] | — | ≥ 1 scene |
| `source_path` | str \| None | None | |
| `base_dir` | str | `.` | directory used to resolve relative paths |

### 2.2 `Scene`
| Field | Type | Rule |
| --- | --- | --- |
| `id` | str | unique (FD-E009) |
| `index` | int | 1-based |
| `line` | int | line of the first scene line |
| `layout` | str | A.3 inference when absent |
| `duration` | float \| `"auto"` | |
| `transition` | `Transition` | |
| `enter` | `Enter` | |
| `classes` | list[str] | |
| `style` | `Style` | `bg`→background, `color`, `accent`, `font` |
| `elements` | list[`Element`] | |
| `narration` | dict[str, `Narration`] | key = lang |
| `extra` | dict[str, str] | unknown directives (kept, warned) |

### 2.3 `Element`
| Field | Type | Notes |
| --- | --- | --- |
| `id` | str | `<scene>-e<n>` or `#id` |
| `kind` | `heading`\|`paragraph`\|`list`\|`code`\|`table`\|`image`\|`video`\|`html`\|`mermaid` | |
| `role` | `kicker`\|`headline`\|`body`\|`quote` | headings/paragraphs |
| `line` | int | |
| `level` | int \| None | headings |
| `text` | str | plain text (for i18n, lint) |
| `html` | str | rendered inline HTML (headings/paragraphs) |
| `items` | list[`ListItem`] | lists: `{id, text, html, attrs}` |
| `code` | `CodeBlock` \| None | `{lang, source, steps: list[tuple[int,int]]}` |
| `table` | `Table` \| None | `{header: list[str], rows: list[list[str]], row_lines: list[int]}` |
| `src` | str \| None | media path (relative to base_dir) |
| `alt` | str | |
| `attrs` | dict[str, str] | from `{…}` |
| `classes` | list[str] | |
| `enter` | `Enter` \| None | element override |
| `at` | float \| None | element start override |

### 2.4 `Directive` value types
`Transition {name: fade|slide|wipe|zoom|cut, duration: float ≥ 0}` ·
`Enter = rise|blur|zoom|wipe|none` ·
`Style {background, color, accent, font, code_font: str|None, font_scale: float|None}` ·
`Music {src: str, volume=0.25, duck=0.3, fade_out=1.0}`.
`DirectiveSet` (parser-internal) holds the raw key → value map with each key's line.

### 2.5 `Narration`
`{lang: str, text: str, line: int, id: str}`. The id is `<scene>-say` (source language) or `<scene>-say-<lang>`.

### 2.6 `Timeline`
| Model | Fields |
| --- | --- |
| `Timeline` | `title, width, height, fps, duration, frames, lang, scenes: list[SceneTiming], animations: list[AnimationSpec], audio: list[Clip]` |
| `SceneTiming` | `id, index, layout, start, duration, end, start_frame, end_frame, visible_end, transition: TransitionTiming, narration: Clip \| None, elements: list[ElementTiming]` |
| `TransitionTiming` | `name, duration, start, end` |
| `ElementTiming` | `id, kind, role, enter, start, end` |
| `AnimationSpec` | `target, keyframes, start, duration, easing` (API §D.3) |

### 2.7 `Clip`
`{kind: narration|music|video-audio, src: str, start: float, duration: float, offset: float = 0, volume: float = 1, lang: str | None, words: list[WordTiming]}`

### 2.8 `RenderJob`
| Field | Type |
| --- | --- |
| `id` | str (uuid4 hex) |
| `status` | `queued`\|`running`\|`done`\|`failed`\|`cancelled` |
| `stage` | `audio`\|`compile`\|`capture`\|`encode`\|None |
| `frame`, `frames` | int |
| `progress` | float 0–1 |
| `outputs` | list[str] |
| `error` | str \| None (`FD-Exxx: …`, codes from API §A.6 incl. the 6xx block) |
| `created_at`, `updated_at` | float (monotonic seconds since server start; not used by rendering) |

State machine:

```
queued ──start──▶ running ──ok──▶ done
   │                 ├──error──▶ failed
   └──cancel──▶ cancelled ◀──cancel──┘
```
Terminal states (`done`, `failed`, `cancelled`) never change. `cancel_render` on a terminal
job returns it unchanged.

### 2.9 `CaptionCue`
`{index: int ≥ 1, start: float, end: float > start, lines: list[str] (1–2, ≤ 42 chars), lang: str}`

### 2.10 `I18nEntry`
`{id: str, kind: narration|text, source: str, source_hash: str (sha256[:12]), text: str, origin: machine|human, machine_hash: str | None}`

### 2.11 `Diagnostic`
`{code: str, severity: error|warning|info, message: str, file: str | None, line: int | None, scene: str | None}`

## 3. Files

### 3.1 `framedown.toml` (optional, next to the `.md` or at the project root)
```toml
[project]
root = "."                 # confinement root
[render]
workers = 1
quality = "final"
[limits]
max_duration = 1800        # seconds
max_width = 3840
max_height = 3840
[security]
allow_cloud = false
allow_scripts = false
[tts]
engine = "auto"
[translate]
engine = "command"
command = []               # e.g. ["python", "translate.py"]
```
Unknown sections or keys → warning; invalid types → `FD-E013`.

### 3.2 `i18n/<lang>.yaml`
```yaml
# framedown translation catalog — edit `text`; set origin: human to protect an entry
lang: en
source_lang: es
entries:
  s1-e2:
    kind: text
    source: "Markdown → vídeo"
    source_hash: 3f1a9c0b2d4e
    text: "Markdown → video"
    origin: machine
    machine_hash: 7b2e1f90aa01
```
Merge rules: a missing id is added with `text: ""`. An entry whose `source_hash` changed and
which is still machine-origin (text hash == `machine_hash`) is re-queued. An entry with
`origin: human`, or whose text hash ≠ `machine_hash`, is never overwritten. Entries whose ids
no longer exist are kept under `stale:`.

### 3.3 Cache layout
`.framedown/cache/tts/<sha256>.wav` + `.json` (word timings) · `.framedown/build/<hash>/index.html` ·
`.framedown/frames/<video-sha>/%06d.png` (extracted video frames) · `.framedown/snapshots/`.

## 4. JSON Schema
Generated with `Video.model_json_schema(mode="validation")`, serialized with
`json.dumps(sort_keys=True, indent=2)` so the output is byte-stable; snapshot-tested.

## Constitution check
Art. 4: times are quantized floats from the timeline; `RenderJob` timestamps are never read by rendering.
Art. 8: the models are part of the Python API.
