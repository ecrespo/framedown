# framedown user guide

This guide takes you from an empty folder to a narrated, subtitled video in several languages.
Each step shows the commands to run and the Markdown to write. The README is the full reference;
this page is the walkthrough. Ready-made projects live in [`examples/`](../examples/), and the
first of them, [`01-framedown-tour`](../examples/01-framedown-tour/), is this guide as a video.

## 1. Install

framedown needs **Python ≥ 3.14**, **ffmpeg** and a **Chromium headless shell** (downloaded by
framedown itself).

```bash
pip install framedown              # once released on PyPI; until then, from source:
git clone <repo> framedown && cd framedown && uv sync
```

Then download the browser once and check the setup:

```bash
framedown install                  # Chromium headless shell for rendering
framedown doctor                   # chromium: ok · ffmpeg: ok · fonts: ok
framedown --version
```

No ffmpeg on your system? `pip install "framedown[ffmpeg]"` bundles one, or point
`FRAMEDOWN_FFMPEG` at a binary. Optional extras: `preview` (live preview), `tui` (terminal UI),
`mcp` (server for AI agents), `captions` (speech alignment), `all`.

## 2. Write a video

Start a project with a template, or write `video.md` from scratch:

```bash
framedown init my-video            # writes my-video/video.md and my-video/framedown.toml
framedown list layouts             # what each scene can look like
framedown list themes
```

A video is a Markdown file. The **front matter** sets the canvas and the defaults; each `---`
starts a new **scene**; an HTML comment at the top of a scene holds its **directives**.

```markdown
---
framedown: 1
title: Coffee in three steps
lang: en
size: 16:9
fps: 30
theme: midnight
transition: fade 0.6
duration: 4
---

<!-- layout: title, enter: blur -->
## A tiny guide
# Better coffee

---

<!-- layout: list, duration: 5, transition: slide 0.8 -->
# Three steps
- Grind fresh
- Weigh the water
- Wait four minutes

---

<!-- layout: stat, transition: zoom 0.7 -->
## Ratio
# 1 : 16
Coffee to water, by weight.
```

What you can put in a scene:

- **Headings:** `##` is the kicker (small, above), `#` the headline.
- **Text, lists, tables, images, code blocks, Mermaid diagrams.** The layout is inferred from
  the content when you don't set one: a table of numbers becomes `bars`, a lone image `media`,
  a code block `code`.
- **Layouts:** `title`, `list`, `stat`, `code`, `media`, `bars`, `line`, `donut`, `mermaid`,
  `quote`, `split`.
- **Directives:** `layout`, `duration` (seconds or `auto`), `transition` (`cut`, `fade`,
  `slide`, `wipe`, `zoom` + seconds), `enter` (`rise`, `blur`, `zoom`, `wipe`, `none`), `class`.
- **Attributes** after an element: `![Beans](assets/beans.jpg){kenburns=in}` slowly zooms a
  picture; ```` ```python {steps="1-2,3-4"} ```` highlights line ranges one after another.

Keep scenes short: at most about **12 words on screen**. Say the rest with narration (section 5).

## 3. Check it before rendering

Rendering takes a while; checking takes a second. Run these as you write:

```bash
framedown validate video.md        # errors with file:line, e.g. error[FD-E004]: unknown transition
framedown plan video.md            # each scene's start, duration and transition
framedown check video.md           # too many words, narration too fast, missing files
framedown check video.md --strict  # warnings fail too (good for CI)
framedown snapshot video.md --at s2.mid,s3.in --out-dir shots
```

`snapshot` writes PNG frames without rendering the whole video. Times are seconds or scene
aliases: `s2` (start of scene 2), `s2.mid` (its middle), `s2.in` (middle of its transition),
`s2.end`. Look at the middle of every scene and at each transition.

To watch while you edit, install the `preview` extra and run `framedown preview video.md`: a page
on `http://127.0.0.1:8765/` with a scrubber that reloads on every save. The `tui` extra adds a
terminal UI: `framedown tui video.md`.

## 4. Render

```bash
framedown render video.md --quality draft -o draft.mp4   # half resolution, fast
framedown render video.md                                # final quality → video.mp4
framedown render video.md -o video.webm                  # WebM; also .mkv and .gif
framedown render video.md --size 9:16 -o vertical.mp4    # other aspect ratios
framedown render video.md --workers 4                    # parallel browsers
```

Frames are deterministic: the same file renders the same video, frame by frame.

Output paths (`-o`, `--out-dir`) are relative to the video's folder, and they must stay inside
the project: `framedown render talks/intro/video.md -o out/intro.mp4` writes
`talks/intro/out/intro.mp4`. Without `-o` the video lands next to its `.md`.

## 5. Narration and captions

Write what should be **spoken** in a `> [!SAY]` block. It is never shown on screen, and
`duration: auto` makes the scene as long as its narration.

```markdown
---
framedown: 1
title: Narrated
lang: en
captions: on
---

<!-- layout: title, duration: auto -->
# Better coffee

> [!SAY] Good coffee takes three things: fresh beans, the right ratio and a little patience.
```

Narration needs a text-to-speech engine. framedown ships `tone`, a deterministic placeholder
that is perfect for drafts and CI (a tone per word, with exact timings). For real voices install
the separate [`framedown-kokoro`](../plugins/framedown-kokoro/) package.

```bash
framedown render video.md --tts tone            # draft timing, no voice model needed
pip install framedown-kokoro                    # real local voices
framedown list voices
framedown voices preview --text "Hello there" --lang en -o hello.wav
framedown render video.md                       # tts: auto picks the best installed engine
```

**Captions** come from the narration. With `captions: on` (the default) a render writes
`video.en.srt` and `video.en.vtt` next to the video; `captions: burn` also draws them into the
frames and reserves a caption band at the bottom of narrated scenes so diagrams, charts and text
stay visible above the subtitles (`check --render` warns with `FD-W107` if custom HTML or CSS
crosses the band); `captions: off` writes none. Add background music with `music: assets/bed.mp3`
in the front matter: it loops and ducks under the voice.

## 6. Several languages

Write the video in one language and declare the others. framedown keeps the translations in
`i18n/<lang>.yaml`, one entry per heading, paragraph, list item, table label and narration.

```markdown
---
framedown: 1
title: Café en tres pasos
lang: es
languages: [es, en]
sync: longest
---

<!-- layout: title, duration: auto -->
# Mejor café

> [!SAY] Un buen café necesita tres cosas.
```

```bash
framedown translate video.md --to en                  # fills i18n/en.yaml
framedown render video.md --lang es,en                # video.es.mp4 and video.en.mp4, each with .srt/.vtt
framedown render video.md --lang es,en --mode tracks  # one MP4 with an audio and subtitle track per language
framedown snapshot video.md --at s1.mid --lang en     # check the English frames
```

- `translate` sends the texts to a translator plugin. The built-in one runs your command from
  `framedown.toml` (`[translate] command = ["python", "translate.py"]`), which reads
  `{"source", "target", "texts"}` as JSON and prints `{"texts": [...]}`. Through MCP, the AI
  agent you are talking to does the translating.
- Open `i18n/en.yaml` and edit any `text`: your edits are never overwritten. When the source
  text changes, machine translations are redone and old entries move under `stale:`.
- `sync: longest` gives every language the same scene lengths (needed by `--mode tracks`), so
  the videos stay in step. A missing translation falls back to the source text (`FD-W401`).
- `voices: {en: af_heart}` in the front matter picks a voice per language.

## 7. Marp decks

Already have slides in [Marp](https://marp.app/)? Import them: presenter notes become narration
(and the slide gets `duration: auto`, so it lasts as long as its notes take to say), and Marp
directives become scene directives.

```bash
framedown import marp deck.md -o video.md            # writes and validates video.md
framedown render video.md --tts tone
framedown export video.md --format marp -o deck-out  # and back: deck-out/deck.md
```

`export` also writes a HyperFrames composition (`--format hyperframes`) or a standalone HTML
player (`--format html`).

## 8. Examples

Every example in [`examples/`](../examples/) validates and renders. Copy one and change it:

| Example | Shows |
| --- | --- |
| [`01-framedown-tour`](../examples/01-framedown-tour/) | This guide as a narrated video, English with a Spanish translation |
| [`02-feature-showcase`](../examples/02-feature-showcase/) | Every layout, code steps, Mermaid, charts, Ken Burns, burned captions |
| [`03-multilingual-tracks`](../examples/03-multilingual-tracks/) | Spanish source, English and French audio and subtitle tracks in one file |
| [`04-marp-deck`](../examples/04-marp-deck/) | A Marp deck to import and render |

```bash
framedown render examples/01-framedown-tour/video.md --lang en,es -o out/tour.mp4
```

## 9. Working with an AI agent

framedown includes an MCP server and an agent skill, so an assistant can write, check and
render videos for you:

```bash
pip install "framedown[mcp]"
framedown skills install                # teaches the agent the format and the review loop
framedown mcp --root ./my-video         # stdio server for Claude Code, Claude Desktop, …
```

The agent follows the same loop as this guide: validate → plan → check → snapshot → draft
render → final render.

The [`skills/`](../skills/) folder has a variant of the skill for Claude Code, one for Claude
Desktop (upload `skills/claude-desktop/framedown.zip` and connect the MCP server) and a general
one for any agent that can run shell commands, each with its set-up steps.

## Troubleshooting

| Message | Meaning and fix |
| --- | --- |
| `FD-E600` | Narration but no TTS engine: use `--tts tone` or install `framedown-kokoro` |
| `FD-E401` | `--mode tracks` with several languages needs `sync: longest` |
| `FD-E500` | A path points outside the project root: keep media inside the project folder |
| `FD-W102` | More than 12 words on screen: move text into narration |
| `FD-W103` | Narration faster than ~2.5 words/s: lengthen the scene or use `duration: auto` |
| `FD-W107` | Content crosses the burned caption band (`captions: burn`): move raw HTML/CSS above `--fd-caption-band` |
| `FD-W401` | A translation is missing: run `translate` or fill `i18n/<lang>.yaml` |
