---
name: framedown
description: Make short videos from Markdown with framedown — explainers, data stories, launch clips, tutorials. Use whenever the user wants a video, animation, slideshow-to-video, MP4/WebM/GIF, or a HyperFrames composition from text, notes, a document or a Marp deck, and framedown (CLI `framedown` or the framedown MCP server) is available. Covers writing the `.md` source (front matter, scenes, directives, layouts, transitions), checking it, looking at frames, and rendering drafts and finals.
---

# framedown

framedown renders a Markdown file into a video. Each scene is separated by `---`; the front
matter sets size, fps, theme and defaults; an HTML comment at the top of a scene holds its
directives. Rendering is deterministic: the same file gives the same frames.

Use the MCP tools when the framedown server is connected (written below as calls such as
`validate(path=...)`); otherwise use the `framedown` command line. Paths are relative to the project root.

## The loop — always follow it

1. **Write** `video.md` (start from `init(...)` / `framedown init` if the folder is empty).
2. **validate** — `validate(path=...)` / `framedown validate video.md`. Fix every error before going on.
3. **plan** — `plan(path=...)` / `framedown plan video.md`. Check scene order, durations and the total.
4. **check** — `check(path=..., strict=true)` / `framedown check video.md --strict`. Fix density and file findings.
5. **snapshot** — look at frames: the middle of every scene and the middle of every transition:
   `snapshot(path=..., at=["s1.mid", "s2.in", "s2.mid", …])` / `framedown snapshot video.md --at s1.mid,s2.in,s2.mid`.
   Read the images. Fix anything cramped, overflowing, unreadable or off-brand, then repeat from 2.
   Run `check(..., render=true)` / `framedown check video.md --render` for overflow.
6. **draft render** — `render(path=..., quality="draft")` then poll `render_status(job_id=...)`
   (or `framedown render video.md --quality draft`). Half resolution, fast.
7. **final render** — `render(path=...)` / `framedown render video.md -o video.mp4`.

Never skip straight to the final render. Never report a video as done without having looked
at its snapshots.

## Limits that keep videos watchable

- **≤ 12 on-screen words per scene** (code blocks excepted). Split a crowded scene in two.
- **Narration ≈ 2.5 words per second** of scene duration; longer narration → longer scene or
  `duration: auto` (from framedown 0.3).
- 3–6 s per scene; 0.4–0.9 s transitions; one idea per scene.
- Headlines short (≤ 6 words), kickers ≤ 4 words.

## Minimal file

```markdown
---
framedown: 1
title: Why caching matters
size: 16:9
fps: 30
theme: midnight
transition: fade 0.6
duration: 4
---

<!-- layout: title, enter: blur -->
## Performance
# Why caching matters

---

<!-- layout: stat, transition: wipe 0.8 -->
# 40×
Faster reads from memory than from disk.
```

## References

- `references/format.md` — front matter, scene directives, blocks, attributes, error codes.
- `references/layouts.md` — layouts and what each expects.
- `references/motion.md` — transitions, enter effects, timing.
- `references/voice.md` — narration syntax (audio arrives in framedown 0.3).
- `references/review.md` — what to look for in snapshots; fixing findings.
- `references/recipes/` — `explainer.md`, `data-story.md`, `launch.md`.

Other tools: `list_layouts()`, `list_themes()`, `list_voices(lang=...)`,
`export(path=..., format="hyperframes")` (or `"html"` for a browser player),
`cancel_render(job_id=...)`. CLI equivalents: `framedown list layouts`, `framedown export video.md --format hyperframes`.
