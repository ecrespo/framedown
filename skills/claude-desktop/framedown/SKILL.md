---
name: framedown
description: Make videos from Markdown with the framedown MCP server in Claude Desktop — explainers, tutorials, data stories, launch clips, narrated and subtitled in several languages. Use whenever the user wants a video, an animation, an MP4/WebM/GIF, a talk or slides turned into a video, and the framedown tools (validate, plan, check, snapshot, render) are connected. Covers writing the `.md` source, checking it, looking at frames, narration, captions, translations and rendering drafts and finals.
---

# framedown for Claude Desktop

framedown renders a Markdown file into a video. Each scene is separated by `---`; the front
matter sets size, fps, theme and defaults; an HTML comment at the top of a scene holds its
directives (`layout`, `duration`, `transition`, `enter`). Rendering is deterministic: the same
file gives the same frames.

In Claude Desktop you work only through the **framedown MCP tools**; there is no shell. Every
path is relative to the folder the server was started with (its project root), and nothing
outside it can be read or written. If the tools are missing, tell the user to add the
framedown server to Claude Desktop (see the `skills/README.md` of the framedown repository).

Tools take either `path` (a `.md` file in the project) or `source` (the Markdown text itself),
so `validate(source=...)` checks a draft before it exists as a file. The framedown tools do not
write arbitrary files: to save `video.md`, use a filesystem extension pointed at the same folder
if one is connected, or give the user the complete file to save. `init(dir="my-video")`
scaffolds `my-video/video.md` and `framedown.toml` to start from.

## The loop — always follow it

1. **Write** the video (`init(dir=...)` scaffolds one).
2. **validate** — `validate(path="video.md")`. Fix every error (they carry the line).
3. **plan** — `plan(path="video.md")`. Check scene order, durations and the total.
4. **check** — `check(path="video.md", strict=true)`. Fix word density, narration rate and missing files.
5. **snapshot** — `snapshot(path="video.md", at=["s1.mid", "s2.in", "s2.mid"])` returns the
   frames as images: look at the middle of each scene and of each transition. Fix anything
   cramped, overflowing or unreadable, then repeat from 2. `check(path="video.md", render=true)`
   also measures overflow.
6. **draft render** — `render(path="video.md", quality="draft")` returns a `job_id` at once; poll
   `render_status(job_id=...)` until it is done (`cancel_render(job_id=...)` stops it).
7. **final render** — `render(path="video.md", output="out/video.mp4")`, then report the paths.

Never skip straight to the final render, and never report a video as done without having
looked at its snapshots.

## Limits that keep videos watchable

- **≤ 12 on-screen words per scene** (code blocks excepted). Split a crowded scene in two.
- **Narration ≈ 2.5 words per second**; use `duration: auto` so a scene lasts as long as its narration.
- 3–6 s per scene without narration; 0.4–0.9 s transitions; one idea per scene.
- Headlines ≤ 6 words, kickers ≤ 4 words.

## Minimal file

```markdown
---
framedown: 1
title: Why caching matters
lang: en
size: 16:9
theme: midnight
transition: fade 0.6
---

<!-- layout: title, duration: auto, enter: blur -->
## Performance
# Why caching matters

> [!SAY] Every fast app you use relies on one simple trick.

---

<!-- layout: stat, duration: auto, transition: wipe 0.8 -->
# 40×
Faster reads from memory than from disk.

> [!SAY] Reading from memory is about forty times faster than reading from disk.
```

## Narration, captions and languages

- `> [!SAY] text` is spoken, never shown. `list_voices(lang="en")` lists the voices installed
  on the user's machine; `tts_preview(text="Hello", lang="en")` renders a sample. Pass
  `tts="tone"` to `render` for a quick timing draft without a voice model.
- `captions: on` (default) writes `.srt`/`.vtt` next to the video; `captions: burn` also draws them.
- Several languages: `languages: [en, es]` and `sync: longest` in the front matter. Call
  `translate(path="video.md", to=["es"])`: it returns the texts still to translate. Translate
  them yourself and write them with `apply_translations(path="video.md", lang="es", entries=[{"id": ..., "text": ...}])`.
  Render with `render(path="video.md", lang=["en", "es"])`, adding `mode="tracks"` for one file
  with an audio and subtitle track per language.
- Other tools: `list_layouts()`, `list_themes()`, `export(path="video.md", format="html")`
  (also `"hyperframes"` or `"marp"`).

## References

- `references/format.md` — front matter, scene directives, blocks, attributes, error codes.
- `references/layouts.md` — the eleven layouts and what each expects.
- `references/motion.md` — transitions, enter effects, timing.
- `references/voice.md` — narration, voices, captions.
- `references/review.md` — what to look for in snapshots; fixing findings.
- `references/recipes/` — `explainer.md`, `data-story.md`, `launch.md`.

The references sometimes show command-line equivalents; in Claude Desktop use the tool with
the same name instead.
