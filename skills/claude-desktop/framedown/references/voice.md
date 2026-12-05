# Narration

Write what the narrator says in a `> [!SAY]` blockquote inside the scene; it is never shown
on screen. `> [!SAY:es]` gives the text for another language.

```markdown
<!-- layout: stat, duration: 5 -->
# 40×
Faster reads from memory.

> [!SAY] Reading from memory is about forty times faster than going to disk.
```

Budget about **2.5 words per second** of scene: 5 s ≈ 12 words. `check` reports `FD-W103`
when a narration is too long for its scene.

## Engines

- `tone` (built in): deterministic beeps with exact word timings. Use it for drafts, timing
  checks and CI: `render(..., tts="tone")` / `framedown render video.md --tts tone`.
- `kokoro`: real voices, from the separate package `pip install framedown-kokoro`.
  `tts: auto` (the default) picks it when installed; without any engine, rendering narration
  fails with `FD-E600` (exit 3).
- Cloud engines need `allow_cloud = true` under `[security]` or `--allow-cloud` (`FD-E502`).

Audition a voice with `tts_preview(text, voice, lang, engine)` (MCP) or
`framedown voices preview --text "…" --voice V -o hi.wav`; `list_voices(lang)` lists voices.
Front matter `voice:` sets the source-language voice, `voices: {es: …}` the others.

## Timing, music and captions

- `<!-- duration: auto -->` sizes a scene to its narration: audio + 0.3 s lead + 0.5 s tail.
  Without narration it falls back to the default duration (`FD-W202`).
- Narration starts 0.3 s after the scene starts.
- `music: {src: assets/bed.mp3, volume: 0.25}` loops or trims the track, fades it out over the
  last second and ducks it under the narration.
- Captions: `<output>.<lang>.srt` and `.vtt` are written next to the video; `captions: burn`
  draws them into the frames and reserves a bottom caption band on narrated scenes so content
  stays clear of two-line subtitles (`captions: off` disables them). `FD-W302` flags cues faster
  than 17 characters per second — shorten the narration or lengthen the scene.

## Other languages

List output languages in the front matter (`languages: [es, en]`, `voices: {en: …}`). Texts for
each language live in `i18n/<lang>.yaml`:

1. `translate(path, to=["en"])` returns, per language, the `pending` entries `{id, kind, source}`.
2. Translate each `source` yourself — keep the meaning short enough for the scene, keep inline
   Markdown markers (`*`, `**`, backticks) — and call
   `apply_translations(path, lang="en", entries=[{id, text}, …])`.
3. Entries with `origin: human`, or edited by hand, are never overwritten.

Render with `render(path, lang=["es", "en"])` (one file per language: `video.es.mp4`, …) or
`mode="tracks"` for one MP4 with an audio and subtitle track per language — that needs
`sync: longest`, which gives every language the longest scene durations (`FD-E401` otherwise).
Missing entries fall back to the source text (`FD-W401`).
