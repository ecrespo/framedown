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

framedown 0.2 parses and checks narration; synthesis, `duration: auto`, music and captions
arrive in framedown 0.3. Until then `list_voices()` returns an empty list.
