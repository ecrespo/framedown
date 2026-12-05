# Proposal — Caption safe area for burned captions

| Field | Value |
| --- | --- |
| Date | 2026-11-30 |
| Requested by | Project owner (chat: "se solapa el mermaid con los subtítulos, analiza el error y cómo corregirlo, crea los artefactos SDD para corregirlo") |
| Status | Approved (2026-12-05 — owner in chat; A-1 confirmed as 0.1.1 *Fixed*, A-6 renamed to `--fd-caption-band`) |
| Base specs | `specs/prd/framedown.md` §6.9 CAP, §6.11 CHK; `specs/api/framedown-api-v1.md` §A.6, §D.1; `specs/technical/framedown-architecture.md` ADR-007 |
| Target release | 0.1.1 (patch) |

## Problem

With `captions: burn`, the caption box is drawn on top of scene content. It is visible in the
published feature showcase (`docs/videos/showcase.mp4`, source
`examples/02-feature-showcase/video.md`):

| Scene | What the caption covers |
| --- | --- |
| Mermaid (`flowchart TD`, 0:28–0:44) | The last rank of the diagram: the `Render` and `Snapshot again` nodes |
| Line chart | The axis labels (`W1`…`W4`) |
| Donut chart | The bottom of the legend when the cue has two lines |
| Split (both variants) | The lower edge of the picture |

The tour (`examples/01-framedown-tour`) uses `captions: on`, so its published videos carry no
burned captions and do not show the defect; its Mermaid scene is a short `LR` diagram that
would not reach the caption even with `burn`. The defect is general, not specific to Mermaid:
it affects every layout whose content fills the height of the frame.

## Root cause

1. `compile/html.py` (`base_css`) positions `.fd-captions` absolutely at `bottom: 6 %` of the
   frame height with `z-index: 10000`, above every scene. At 1920×1080 a two-line cue is
   `2 × 1.3 × 45.36 px` of text plus `0.5 em` of padding ≈ 141 px tall, so the box covers
   **y = 875…1015 px**.
2. `layouts/templates/layouts.css` gives every `.fd-layout` a fixed `padding: 6rem 7.5rem`
   (`1rem = min(w, h) / 54` → 120 px at 1080p), so layout content may reach **y = 960 px**.
3. Nothing connects the two. Layouts that stretch to the content height (`mermaid` uses
   `flex: 1` with an SVG at `height: 100 %`; `line`, `donut` and `split` do the same) therefore
   put content in the 85 px band between 875 and 960 px that the caption also uses.
4. `check` does not see it: `FD-W104` only reports content outside the canvas or larger than
   its own box, and REQ-CAP-004 only requires the cue text to be correct, not that it leaves
   content visible. No requirement covers the interaction, so no test failed.

Measured on the published frame at 0:30 (scaled 1280×720): caption box top at y ≈ 583 px
(= 875 px at 1080p), diagram bottom at y ≈ 600 px (= 900 px).

## What changes

- **Caption safe area.** WHILE a video burns captions, every scene that has narration
  reserves a band at the bottom of the frame as tall as the largest possible cue (two lines)
  plus a gap. The compiler exposes it to CSS as `--fd-caption-band` on the scene, and the
  built-in layouts use it as their bottom padding (`max(6rem, var(--fd-caption-band, 0px))`).
  Layout content is laid out above the band, so nothing sits under the caption.
- **Stable layout.** The band depends only on (captions mode, scene has narration, frame
  size), never on the synthesized cues. `validate`, `check`, `snapshot` and `preview` therefore
  show the same layout as the final render, before any speech is synthesized, and the layout
  does not change with the TTS engine.
- **New check rule `FD-W107`.** `check` warns when an element of a narrated scene intersects
  the caption band in a `burn` video. It catches raw HTML, user CSS and third-party layouts
  that ignore the variable.
- **Plugin contract.** `docs/plugins.md` and API §D.1 document `--fd-caption-band` for layout
  authors.
- **Examples.** `docs/videos/showcase.mp4` and its cover are rendered again.

## What does not change

- Videos with `captions: on` or `off`: `--fd-caption-band` is not set, the padding stays
  `6rem`, and frames are unchanged (the golden frames of the reference fixture must not move).
- Full-bleed media (`media` layout, Ken Burns): the picture still fills the frame and the
  caption is drawn over it, as subtitles are on any video. Only the text block of the `media`
  layout moves above the band.
- The Markdown format, CLI, MCP tools, Python API and the `window.__fd` runtime contract.
  No format bump.
- Caption cue building (REQ-CAP-001…003) and the caption box style.

## Alternatives considered

| Option | Why not |
| --- | --- |
| Shrink only the Mermaid SVG | Fixes one layout; line, donut, split and raw HTML keep the defect |
| Move captions to the top for tall content | Position would jump between scenes; top also holds kickers and headlines |
| Size the band from the real cues of each scene (1 or 2 lines) | Layout would depend on TTS timing, so snapshots before synthesis would differ from the render (weakens the review loop of REQ-SKL-004) |
| Reserve the band in every scene, narrated or not | Wastes 21 % of the height in silent scenes for no benefit |
| Burn captions with ffmpeg instead | Reverses ADR-007 and does not solve the overlap |

## Impact

- **Visual change** for existing `captions: burn` videos: narrated scenes get about 108 px
  less content height at 1080p (band 228 px instead of the 120 px padding). Dense scenes may
  now report `FD-W104` (overflow) and need less content. Recorded in `CHANGELOG.md` under
  *Fixed*.
- Compiled-HTML snapshot (`tests/snapshot/__snapshots__/test_compiled_html.ambr`) changes:
  one CSS rule and, for `burn` fixtures, a `style` attribute.
- Third-party layouts built on `.fd-layout` get the fix without changes; others can read the
  variable.

## Constitution check

- Art. 1/2: each new MUST gets a red test first (`test(T-8NN): … [red]`), marked with its REQ.
- Art. 4: the band is a pure function of the input; no timing or engine output is involved.
- Art. 5: unit tests cover the band arithmetic; browser geometry tests are `runtime` tests
  that already exist in the fast suite budget; the full render is `e2e`.
- Art. 8: behaviour of a public format value (`captions: burn`) changes → this delta, a
  CHANGELOG entry and a patch release. The plugin contract gains one documented CSS variable.
- Art. 9: specs folded in the same pull request; everything in English.
