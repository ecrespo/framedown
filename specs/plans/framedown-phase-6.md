# framedown — Implementation Plan · Phase 6 · Content (0.6 → 1.0 candidate)

| Field | Value |
| --- | --- |
| Status | Approved (owner pre-approval) |
| Tasks | `specs/tasks/framedown-phase-6-tasks.md` |
| Analyze | `specs/analyze/2026-11-28-phase-6.md` |
| Delta | `changes/2026-11-phase-6-clarifications` (Mermaid subset, step/Ken Burns semantics) |

## 1. Summary
Richer content: code steps, Mermaid flowcharts drawn as SVG, embedded video clips (frames and
audio), Ken Burns on images, the layouts `line`, `donut`, `mermaid`, `quote`, `split`, Marp
import and export, and a plugin authoring guide. The gate closes G6 (Analyze with 0 critical).

## 2. Deliverables
| # | Deliverable | REQs |
| --- | --- | --- |
| D6.1 | Code steps: `{steps="1-3,4-6"}` parsed, `FD-E007`, per-line highlight animation | FMT-013 |
| D6.2 | Mermaid flowchart parser (`FD-E008`) + layered SVG layout + `mermaid` layout | FMT-014, LAY-002 |
| D6.3 | `line` and `donut` SVG charts revealed 1.2 s after the enter lead | LAY-002, LAY-008 |
| D6.4 | `quote` and `split` layouts | LAY-002 |
| D6.5 | Video elements: attributes, pre-extracted frames, clip audio in the mix | FMT-011, RND-008 |
| D6.6 | Ken Burns on images (`kenburns=in\|out\|left\|right`) | API A.5 |
| D6.7 | `framedown import marp FILE` (+ MCP prompt unchanged) | CLI-011, EXP-003 |
| D6.8 | `export --format marp` | EXP-004 |
| D6.9 | Plugin authoring guide (`docs/plugins.md`), skill references for the new layouts | LAY-005 (docs) |
| D6.10 | Gate (G6) | all Phase 6 MUST |

## 3. Design notes
- **Code steps.** `CodeBlock.steps` holds 1-based inclusive ranges; a range outside the block
  fails with `FD-E007` at the fence line. The `code` layout splits the time between the end of the
  block's enter and the scene's visible end into equal step windows; each highlighted line
  (`.fd-line[data-line]`) gets **one** animation whose keyframes (with offsets) hold opacity 1
  while its step is active and 0.35 otherwise, with 0.25 s fades. One animation per line avoids
  stacking `fill: both` animations on the same property.
- **Mermaid (ADR-008).** `framedown/mermaid.py`: header `graph|flowchart TD|TB|LR|RL|BT`; nodes
  `A`, `A[t]`, `A(t)`, `A{t}`, `A((t))`, `A([t])`; edges `-->`, `---`, `-.->`, `==>`, labels
  `-->|t|` and `-- t -->`; chains `A --> B --> C`; `;` or newline separators; `%%` comments.
  Any other diagram type or statement (`subgraph`, `classDef`, `style`, `click`, …) fails with
  `FD-E008` and the statement's line. Layout: ranks by longest path over a DFS that drops back
  edges, one barycenter sweep per rank, node boxes sized from text length, edges as straight
  paths between box borders. SVG nodes carry `data-fd-node`, edges `data-fd-edge` with
  `pathLength="1"`; nodes enter in rank order (stagger 0.15 s), each edge draws after its source.
  All labels are escaped.
- **Charts.** `line`: table `label | series…` (≤ 3 numeric columns) → polylines with
  `pathLength="1"`, `stroke-dashoffset` 1 → 0 from `start + lead` to `start + lead + 1.2`
  (clamped to the scene). `donut`: `label | value` → circle arcs drawn one after another inside
  the same 1.2 s window, legend with values. Theme accent and a derived palette color series.
- **quote / split.** `quote`: the blockquote (role `quote`) set large, the following paragraph
  as attribution. `split`: text elements in one column, the first visual element (image, video,
  code, table, mermaid) in the other; class `.reverse` swaps sides.
- **Video.** `start`, `duration`, `muted`, `loop` attributes are validated (numbers ≥ 0, else
  `FD-E013`). At build time ffmpeg extracts frames at the video fps (`-ss start -t dur`,
  scaled to at most the video width, JPEG q 3) into `.framedown/cache/video/<sha256>/`, keyed on
  (file hash, start, duration, fps, width); the page embeds them as data URLs in the existing
  `img[data-fd-frames]` runtime sequence (`start` = element enter start, `loop`). Unless `muted`,
  a `video-audio` clip (offset = `start`, volume 1) joins the mix when the file has an audio
  stream; captions ignore non-narration clips.
- **Ken Burns.** An image with `kenburns` is wrapped in `.fd-kenburns` (overflow hidden; the
  enter animation stays on the wrapper) and the `<img>` gets a linear transform animation over
  the scene's visible span: `in` scale 1 → 1.15, `out` 1.15 → 1, `left`/`right` pan ±5 % at 1.15.
  `kenburns` alone means `in`.
- **Marp import.** `framedown/importers/marp.py`: front matter drops `marp`, `paginate`,
  `header`, `footer`, keeps `title`, maps `theme` only if a framedown theme of that name exists;
  `<!-- _class: x -->` → `class: x`, `_transition` → `transition`, `_backgroundColor` →
  `background`, `_color` → `color`, merged into one scene directive comment; other HTML comments
  (presenter notes) → `> [!SAY]` blocks; `![bg](x)` → image. The output is validated before it
  is written (`-o`, default `<stem>.framedown.md`, confined).
- **Marp export.** One slide per scene, `marp: true` front matter, scene class/background/color
  as local directives, narration as presenter-note comments; written to `<out>/deck.md`.

## 4. Phase gate (executable)
```
uv run pytest -m e2e tests/e2e/test_phase6_gate.py -q
```
A fixture using every Phase 6 feature renders to MP4 with the expected frame count; the code
step, Mermaid node, chart stroke and Ken Burns states differ at the documented times
(snapshots); the video clip's frames advance and its audio is present; a Marp deck imports,
validates and renders; export → import round-trips scene count and narration;
`tools/traceability.py --phase 6` passes and the Analyze has 0 critical findings.

## Constitution check
Art. 4: every new animation is a WAAPI spec seeked by the runtime; video frames are
pre-extracted (no `<video>` playback). Art. 7: video sources are confined like images; Mermaid
and Marp text is escaped; no new dependency (Mermaid is parsed in Python, ADR-008).
