# Reviewing a video

## What to snapshot

Every scene's middle (`sN.mid`), every transition's middle (`sN.in`, N ≥ 2), and the last
frame of dense scenes (`sN.end`). Read each image before deciding it is fine.

## What to look for

- Text cut off, touching the edges, or overlapping other elements → shorten text, split the
  scene, or pick another layout. `check(..., render=true)` reports `FD-W104` overflow and
  `FD-W107` content under burned captions.
- More than 12 words visible (`FD-W102`) → split the scene.
- Low contrast between text and background → change `style.color`/`bg` or remove a custom background.
- Bars without visible differences → the data does not need a chart; use `stat`.
- Code too small to read → fewer lines (≤ 12) or a `stat`/`list` scene instead.
- A transition that looks broken mid-way → a shorter duration or `fade`.

## Fixing findings

| Finding | Fix |
| --- | --- |
| `FD-E004`/`FD-E005` | use a listed transition / enter name |
| `FD-E006` | chart values must be numbers |
| `FD-E011` | `list_layouts()` for valid names |
| `FD-E012` | the file path is relative to the `.md` file; check spelling |
| `FD-E500` | keep files inside the project root |
| `FD-W102` | ≤ 12 on-screen words |
| `FD-W103` | shorten the narration or lengthen the scene |
| `FD-W107` | raw HTML or custom CSS enters the burned caption band — keep it above `--fd-caption-band` |
| `FD-W201` | the transition is longer than the scene |

Then validate → plan → check → snapshot again. Render a draft before the final.
