---
name: framedown
description: Make videos from Markdown with the framedown command line — explainers, tutorials, data stories, launch clips, narrated and subtitled in several languages. Use whenever the user wants a video, an animation, an MP4/WebM/GIF, a talk or slides turned into a video, or a Marp deck imported, and the agent can run shell commands. Covers installing framedown, writing the `.md` source, checking it, inspecting frames, narration, captions, translations and rendering drafts and finals.
---

# framedown

framedown renders a Markdown file into a video. Each scene is separated by `---`; the front
matter sets size, fps, theme and defaults; an HTML comment at the top of a scene holds its
directives (`layout`, `duration`, `transition`, `enter`). Rendering is deterministic: the same
file gives the same frames. This skill works with any agent that can run shell commands and
look at images.

## Setup

```bash
pip install framedown              # Python ≥ 3.14
framedown install                  # Chromium headless shell
framedown doctor                   # checks Chromium, ffmpeg and fonts
```

Output paths (`-o`, `--out-dir`) are relative to the video's folder and must stay inside it.

## The loop — always follow it

1. **Write** `video.md` (`framedown init my-video` scaffolds one).
2. **validate** — `framedown validate video.md`. Fix every error (they carry `file:line`);
   add `--json` for machine-readable diagnostics.
3. **plan** — `framedown plan video.md --json`. Check scene order, durations and the total.
4. **check** — `framedown check video.md --strict`. Fix word density, narration rate and missing files.
5. **snapshot** — `framedown snapshot video.md --at s1.mid,s2.in,s2.mid --out-dir shots`, then
   look at every PNG: the middle of each scene and the middle of each transition. Fix anything
   cramped, overflowing or unreadable, then repeat from 2. `framedown check video.md --render`
   also measures overflow. If you cannot view images, say so and ask the user to look.
6. **draft render** — `framedown render video.md --quality draft -o out/draft.mp4` (half resolution, fast).
7. **final render** — `framedown render video.md -o out/video.mp4 --json` and report the paths.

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

- `> [!SAY] text` is spoken, never shown. Narration needs a TTS engine: `--tts tone` is a
  built-in placeholder for drafts; the separate `framedown-kokoro` package gives real voices
  (`framedown list voices`, `framedown voices preview --text "Hello" --lang en -o hello.wav`).
- `captions: on` (default) writes `.srt`/`.vtt` next to the video; `captions: burn` also draws them.
- Several languages: `languages: [en, es]` and `sync: longest` in the front matter. Run
  `framedown translate video.md --to es` (with a `[translate] command` in `framedown.toml`), or
  fill `i18n/es.yaml` yourself: translate each entry's `source` into `text` and keep the ids.
  Then `framedown render video.md --lang en,es` (one file per language) or add `--mode tracks`
  for one file with an audio and subtitle track per language.
- A Marp deck: `framedown import marp deck.md -o video.md` (presenter notes become narration).
- Other formats: `framedown export video.md --format html` (also `hyperframes`, `marp`).

## References

- `references/format.md` — front matter, scene directives, blocks, attributes, error codes.
- `references/layouts.md` — the eleven layouts and what each expects.
- `references/motion.md` — transitions, enter effects, timing.
- `references/voice.md` — narration, voices, captions.
- `references/review.md` — what to look for in snapshots; fixing findings.
- `references/recipes/` — `explainer.md`, `data-story.md`, `launch.md`.

The references sometimes show tool calls such as validate(path=...): those belong to the
framedown MCP server; with the command line, run the command of the same name instead.
