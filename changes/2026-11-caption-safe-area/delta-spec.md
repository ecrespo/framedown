# Delta Spec — 2026-11-caption-safe-area

Status: Approved (2026-12-05 — owner in chat; A-1 confirmed as 0.1.1 *Fixed*, A-6 renamed to `--fd-caption-band`). Fold into `specs/` in the pull request that closes T-806.

## ADDED — PRD §5.1 roadmap row
| Phase | Version | Scope |
| --- | --- | --- |
| 8 · Caption safe area | 0.1.1 | Burned captions no longer cover scene content: caption band reserved in narrated scenes, `--fd-caption-band` for layouts, `check` rule `FD-W107`, showcase video rendered again |

## ADDED — PRD §6.9 CAP
| ID | Pri | Ph | Acceptance criterion (EARS) |
| --- | --- | --- | --- |
| REQ-CAP-005 | MUST | 8 | WHILE `captions: burn` is set, THE SYSTEM SHALL set the CSS custom property `--fd-caption-band` on every scene that has narration in the output language to `ceil(height × (0.06 + 2 × 1.3 × 0.042 + 0.5 × 0.042 + 0.02))` px (228 px at 1080 px of height), and SHALL NOT set it on scenes without narration. |
| REQ-CAP-006 | MUST | 8 | WHILE `--fd-caption-band` is set on a scene, THE SYSTEM's built-in layouts SHALL lay out every element that carries `data-fd-id` (and every Mermaid node and chart mark inside it) so that its bounding box ends at or above `height − --fd-caption-band`, except images and videos of the `media` layout and Ken Burns images, which keep filling the frame. |
| REQ-CAP-007 | MUST | 8 | WHEN `captions` is `on` or `off`, THE SYSTEM SHALL compile a page whose scene geometry is identical to the one compiled before this change, so the golden frames of the reference fixture stay within SSIM ≥ 0.98 without being regenerated. |
| REQ-CAP-008 | MUST | 8 | THE SYSTEM SHALL draw the burned caption box entirely inside the caption band: for every cue of ≤ 2 lines, the box's top edge SHALL be at or below `height − --fd-caption-band + height × 0.02`. |

Notes (normative):
- The band is computed from the frame height only; it does not depend on the cues, the TTS
  engine or the language's text length. Narration presence is evaluated per output language
  (after `localize`), with the source narration as fallback (REQ-FMT-009 / REQ-AUD-006).
- The value is written on the scene's `<section>` as an inline `style` next to `z-index`.
- `font_scale` does not change the band: the caption font is a fraction of the frame height.

## ADDED — PRD §6.11 CHK
| ID | Pri | Ph | Acceptance criterion (EARS) |
| --- | --- | --- | --- |
| REQ-CHK-006 | MUST | 8 | IF, in a `captions: burn` video, at the end of a narrated scene an element with `data-fd-id` (other than an image or video) has a bounding box that intersects the caption band by more than 2 px, THEN THE SYSTEM SHALL emit warning `FD-W107` naming the element id, its scene and its source line. |

## ADDED — API §A.6 Error and warning codes
| Code | Meaning |
| --- | --- |
| FD-W107 | Content under the burned captions |

## MODIFIED — API §A.2 front-matter key `captions`
- **Before:** `on` writes SRT/VTT; `burn` also draws them in the video.
- **After:** `on` writes SRT/VTT; `burn` also draws them in the video and reserves the caption
  band at the bottom of narrated scenes (see §D.1, `--fd-caption-band`).
- **Reason:** burned captions covered diagrams, chart labels and pictures (showcase video).

## MODIFIED — API §D.1 Layout plugin
- **Added after the template context:**
  ```
  # CSS contract: a scene section may carry `--fd-caption-band: <N>px` (burned captions).
  # Layouts must keep their content above `height − N`. Layouts whose root uses the built-in
  # `.fd-layout` class get this through its bottom padding
  # (`max(6rem, var(--fd-caption-band, 0px))`).
  ```
- **Reason:** third-party layouts need the same guarantee as the built-ins.

## MODIFIED — Technical design §3.6 and ADR-007
- **ADR-007, added consequence:** because captions are DOM above the scenes, the compiler
  owns a *caption band* and tells layouts about it through `--fd-caption-band`; `check`
  verifies it (`FD-W107`).
- **§3.6:** `compile.html` computes the band (`caption_band(height)`), `captions_html` and
  `base_css` share the same constants so the box and the band cannot drift apart.

## Design (for the technical design, §3.6)

```
caption geometry (fractions of frame height H)
  BOTTOM   = 0.06      # distance from the frame bottom to the box
  FONT     = 0.042     # font size
  LINE     = 1.3       # line height (em)
  PAD      = 0.25      # vertical padding per side (em)
  GAP      = 0.02      # clear space between content and the box
  LINES    = 2         # captions.cues.MAX_LINES

  band(H)  = ceil(H × (BOTTOM + LINES × LINE × FONT + 2 × PAD × FONT + GAP))
           = 228 px at H = 1080, 404 px at H = 1920 (9:16)
```

Files expected to change:

| File | Change |
| --- | --- |
| `src/framedown/compile/html.py` | Caption constants in one place; `caption_band()`; `scenes_html` adds `--fd-caption-band` to narrated scenes when `captions == "burn"`; `base_css` built from the constants |
| `src/framedown/layouts/templates/layouts.css` | `.fd-layout { padding-bottom: max(6rem, var(--fd-caption-band, 0px)); }`; same for `.fd-media-caption`; `.fd-layout-media` keeps `padding: 0` |
| `src/framedown/check/__init__.py` | `caption_findings()` next to `overflow_findings()` (same browser session), `FD-W107` |
| `src/framedown/api.py` | `check()` runs the new rule for `burn` videos |
| `docs/plugins.md`, `docs/guide.md` §5, `README.md` | Document the band and `FD-W107` |
| `src/framedown/skills/framedown/references/{voice,review,layouts}.md` + variants | Mention the band; `tools/build_skills.py` regenerates the copies and the zip |
| `examples/02-feature-showcase` | No source change expected; `docs/videos/showcase.{mp4,jpg}` rendered again |

Edge cases to cover with tests:
- 9:16 and 1:1 frames (band scales with height; caption `max-width: 84 %` unchanged).
- `--lang` with several languages in `files` mode: the band is identical in every language.
- `tracks` mode with `burn`: frames come from the source language; band set where the source
  language has narration.
- A scene with `[!SAY:es]` only, rendered in `en`: falls back to source narration → band set
  only if narration exists after fallback.
- Draft quality (half resolution): band is computed from the rendered height.
- A dense `code` scene that no longer fits: reported by the existing `FD-W104`.

## PRD / API change history rows
| 2026-11-30 | 1.7 | Delta `changes/2026-11-caption-safe-area` folded: Phase 8, REQ-CAP-005…008, REQ-CHK-006, `FD-W107`. |
| 2026-11-30 | 1.8 (API) | `captions: burn` reserves the caption band; `--fd-caption-band` in §D.1; `FD-W107` in §A.6. |
