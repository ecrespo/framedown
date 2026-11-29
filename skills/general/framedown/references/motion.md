# Motion

## Transitions

`transition: fade 0.6` in the front matter sets the default; a scene directive overrides it.
Names: `fade`, `slide` (from the right), `wipe` (left to right), `zoom`, `cut` (instant).
A transition occupies the **first** seconds of the incoming scene, so the video lasts exactly
the sum of the scene durations. If it is longer than the scene, it is clamped (`FD-W201`).

Rhythm: `fade 0.5–0.8` between related scenes; `slide`/`wipe` to mark a new section;
`cut` for punchlines. Do not use a different transition on every scene.

## Enter effects

`enter: rise | blur | zoom | wipe | none` — per video, per scene, or per element
(`{enter=zoom}`). Elements enter in order with a short stagger; list items one by one;
`bars` grow after the table appears. `{at=1.5}` delays one element to 1.5 s into its scene.

## Timing

- Read time: ~0.3 s per on-screen word plus 1 s; never below 3 s for a scene with text.
- Let a stat breathe: 4–5 s.
- Look at `snapshot(..., at=["s3.in"])` to see a transition mid-way and `s3.end` for the last frame.
