# framedown format

## File

```
---            ← front matter (YAML), only at the top
key: value
---
<!-- directives -->   ← first line of a scene (optional)
blocks…
---            ← scene separator: a line that is exactly ---, outside code fences
next scene…
```

UTF-8. Empty scenes are skipped. Errors cite 1-based lines of the whole file.

## Front matter

| Key | Default | Notes |
| --- | --- | --- |
| `framedown` | `1` | format version |
| `title` | file name | |
| `size` | `16:9` | `16:9` (1920×1080), `9:16` (1080×1920), `1:1` (1080×1080) or `WxH` (even, 16–7680) |
| `fps` | `30` | 1–120 |
| `theme` | `midnight` | see `list_themes()` |
| `transition` | `fade 0.5` | default for every scene |
| `duration` | `5` | seconds per scene |
| `enter` | `rise` | default enter effect |
| `style` | `{}` | `background`, `color`, `accent`, `font`, `code_font` (CSS values), `font_scale` (0.5–2) |
| `lang` | `en` | source language (BCP-47) |
| `seed` | `0` | |

Audio and language keys (`voice`, `tts`, `music`, `captions`, `languages`, `voices`, `sync`):
see `voice.md`.

## Scene directives

`<!-- layout: stat, duration: 4, transition: wipe 0.8, enter: zoom -->`

| Key | Value |
| --- | --- |
| `layout` | `title`, `list`, `stat`, `code`, `media`, `bars`, `line`, `donut`, `mermaid`, `quote`, `split` (inferred when missing) |
| `duration` | seconds |
| `transition` | `fade`, `slide`, `wipe`, `zoom`, `cut`, plus seconds: `slide 0.8` |
| `enter` | `rise`, `blur`, `zoom`, `wipe`, `none` |
| `id` | `[a-z][a-z0-9-]*` (default `s1`, `s2`, …) |
| `class` | CSS classes |
| `bg`, `color`, `accent`, `font` | CSS values for this scene |

## Blocks

| Markdown | Becomes |
| --- | --- |
| `## text` before the first `#` | kicker |
| first `# text` | headline |
| paragraph | body text (inline Markdown kept) |
| `-` / `1.` list | list, items enter one by one |
| fenced code | highlighted code; `{steps="1-3,4-6"}` highlights ranges in turn |
| ```` ```mermaid ```` | flowchart drawn as SVG (subset: `graph`/`flowchart`) |
| table | chart data (`bars`: `label \| value`) |
| `![alt](file.png)` | image; `{kenburns=in\|out\|left\|right}` zooms or pans it |
| `![alt](clip.mp4)` | video clip: `{start=2 duration=4 muted loop}` |
| `> [!SAY] text` | narration (not shown on screen) |
| other blockquote | quote |

Attributes at the end of a heading, paragraph or list item, or right after an image:
`{enter=blur at=1.2 .big #intro}` — `at` is seconds from the scene start.

## Diagnostics

`file:line: error[FD-E004]: unknown transition 'spin'`. Errors (`FD-E…`) stop rendering;
warnings (`FD-W…`) do not. Common ones: `FD-E004` transition, `FD-E005` enter, `FD-E006`
non-numeric chart value, `FD-E007` code step outside the block, `FD-E008` unsupported Mermaid, `FD-E011` unknown layout, `FD-E012` missing file, `FD-E500` path
outside the project, `FD-W102` too many words, `FD-W103` narration too long, `FD-W104` overflow,
`FD-W201` transition clamped to the scene.

The JSON Schema of the model: `framedown schema`; the full spec: MCP resource `framedown://spec`.

Importing slides: `framedown import marp deck.md` converts a Marp deck.
