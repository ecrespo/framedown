---
name: framedown
description: Make videos from Markdown with framedown in Claude Code — explainers, tutorials, data stories, launch clips, narrated and subtitled in several languages. Use whenever the user wants a video, an animation, an MP4/WebM/GIF, a talk or slides turned into a video, or a Marp deck imported, and the `framedown` command (or the framedown MCP server) is available. Covers writing the `.md` source, checking it, looking at frames with the Read tool, narration, captions, translations and rendering drafts and finals.
---

# framedown for Claude Code

framedown renders a Markdown file into a video. Each scene is separated by `---`; the front
matter sets size, fps, theme and defaults; an HTML comment at the top of a scene holds its
directives (`layout`, `duration`, `transition`, `enter`). Rendering is deterministic: the same
file gives the same frames.

Run the `framedown` command with the Bash tool. If the framedown MCP server is connected
(`claude mcp add framedown -- framedown mcp --root .`), its tools do the same work — for
example `snapshot(path="video.md", at=["s1.mid"])` returns the frames as images — so use
whichever is available. Paths are relative to the video's folder.

## Install this skill

- For every project: `framedown skills install` copies the skill to `~/.claude/skills/framedown`.
- For one project: copy this `framedown/` folder to `.claude/skills/framedown` in the repository.
- framedown itself: `pip install framedown`, then `framedown install` (Chromium) and
  `framedown doctor` (Chromium, ffmpeg, fonts).

## The loop — always follow it

1. **Write** `video.md` (`framedown init my-video` scaffolds one).
2. **validate** — `framedown validate video.md`. Fix every error (they carry `file:line`).
3. **plan** — `framedown plan video.md`. Check scene order, durations and the total.
4. **check** — `framedown check video.md --strict`. Fix word density, narration rate and missing files.
5. **snapshot** — `framedown snapshot video.md --at s1.mid,s2.in,s2.mid --out-dir shots`, then
   open every PNG with the Read tool and look at it: the middle of each scene and the middle of
   each transition. Fix anything cramped, overflowing or unreadable, then repeat from 2.
   `framedown check video.md --render` also measures overflow in the browser.
6. **draft render** — `framedown render video.md --quality draft -o out/draft.mp4` (half
   resolution, fast). Run long renders in the background.
7. **final render** — `framedown render video.md -o out/video.mp4`.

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
  built-in placeholder for drafts; `framedown-kokoro` gives real voices
  (`framedown list voices`, `framedown voices preview --text "Hello" --lang en`).
- `captions: on` (default) writes `.srt`/`.vtt` next to the video; `captions: burn` also draws them.
- Several languages: `languages: [en, es]` and `sync: longest` in the front matter. Fill
  `i18n/es.yaml` yourself (translate each entry's `source` into `text`, keep the ids), or with
  the MCP server call `translate(path="video.md", to=["es"])` and then
  `apply_translations(path="video.md", lang="es", entries=[...])`. Render with
  `framedown render video.md --lang en,es` (one file per language) or add `--mode tracks`.
- A Marp deck: `framedown import marp deck.md -o video.md` (notes become narration).

## References

- `references/format.md` — front matter, scene directives, blocks, attributes, error codes.
- `references/layouts.md` — the eleven layouts and what each expects.
- `references/motion.md` — transitions, enter effects, timing.
- `references/voice.md` — narration, voices, captions.
- `references/review.md` — what to look for in snapshots; fixing findings.
- `references/recipes/` — `explainer.md`, `data-story.md`, `launch.md`.
