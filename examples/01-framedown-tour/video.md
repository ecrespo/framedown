---
framedown: 1
title: framedown in two minutes
lang: en
languages: [en, es]
sync: longest
size: 1920x1080
fps: 30
theme: midnight
transition: fade 0.6
enter: rise
captions: on
---

<!-- layout: title, duration: auto, enter: blur -->
## A video made with framedown
# Markdown in, video out

> [!SAY] This video was written in Markdown and rendered by framedown. In the next few minutes you will see how to make one yourself, and how an AI agent can make one for you.

---

<!-- layout: code, duration: auto, transition: slide 0.8 -->
## Step 1 · Install
```bash
pip install framedown
framedown install
framedown doctor
```

> [!SAY] First, install the package. Then download the headless browser it renders with, and run doctor to check that the browser, ffmpeg and the fonts are ready.

---

<!-- layout: code, duration: auto, transition: wipe 0.8 -->
## Step 2 · Write
```markdown
---
framedown: 1
size: 16:9
theme: midnight
---
<!-- layout: title -->
# Hello, video
> [!SAY] Narration is spoken, never shown.
```

> [!SAY] Next, write a Markdown file. The front matter sets the size and the theme. Every scene starts with three dashes, and a comment chooses its layout.

---

<!-- layout: list, duration: auto, transition: slide 0.8 -->
## Step 3 · Check
- `validate` · errors
- `plan` · timeline
- `snapshot` · frames

> [!SAY] Before rendering, check your work. Validate points at every error with its line number. Plan prints the timeline. Snapshot saves single frames, so you can look at any moment without rendering the whole video.

---

<!-- layout: mermaid, duration: auto, transition: zoom 0.7 -->
## Step 4 · Render
```mermaid
graph LR
  A[Markdown] --> B[Chromium]
  B --> C[ffmpeg]
  C --> D([MP4])
```

> [!SAY] Then render. framedown captures every frame of your scenes in a headless browser, and encodes the result with ffmpeg. The same file always gives the same video.

---

<!-- layout: code, duration: auto, transition: slide 0.8 -->
## Step 5 · Narration and captions
```bash
framedown render video.md --tts tone
pip install framedown-kokoro
framedown render video.md
```

> [!SAY] Narration comes from say blocks, like the one you are hearing now. Use the tone engine for quick drafts, or install Kokoro for real voices. Subtitle files are written next to the video.

---

<!-- layout: code, duration: auto, transition: wipe 0.8 -->
## Step 6 · Languages
```bash
framedown translate video.md --to es
framedown render video.md --lang en,es
```

> [!SAY] Then add more languages. Translate fills a catalog that you can edit by hand. Render then writes one video and one set of subtitles per language. This tour exists in English and Spanish.

---

<!-- layout: code, duration: auto, transition: slide 0.8 -->
## Step 7 · Claude Code
```bash
framedown skills install
claude mcp add framedown -- framedown mcp --root .
claude "Make a one-minute video about our release"
```

> [!SAY] You can also let an AI agent do all of this. Install the framedown skill, and Claude Code learns the format and the review loop. Then just ask for a video. The agent writes the Markdown, validates it, looks at the snapshots and renders, following the same steps you just saw.

---

<!-- layout: list, duration: auto, transition: wipe 0.8 -->
## Step 8 · Claude Desktop
- Upload `framedown.zip`
- Connect the server
- Ask for video

> [!SAY] In Claude Desktop, upload the skill as a zip file from the skills folder, and connect the framedown server. Then ask for the video in plain words. Claude shows you the frames it checked, and tells you where the finished video is.

---

<!-- layout: title, duration: auto, transition: fade 0.8, enter: zoom -->
## Your turn
# Read docs/guide.md

> [!SAY] Now it is your turn, by hand or with an agent. The user guide, the examples and the skills folder have everything you need. Happy rendering!
