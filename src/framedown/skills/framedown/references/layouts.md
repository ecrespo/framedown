# Layouts

`list_layouts()` / `framedown list layouts` shows what is installed. The built-ins:

| Layout | Use it for | Expects |
| --- | --- | --- |
| `title` | openers, section breaks, closing line | optional `##` kicker, `#` headline, one short paragraph |
| `list` | 2–4 short points | `#` headline + a list (items enter one by one) |
| `stat` | one big number or word | `#` headline is the number (`40×`, `30 fps`), paragraph explains it |
| `code` | short code (≤ 12 lines) | optional `##` kicker + one fenced block |
| `media` | a full-bleed picture | `![alt](file.png)` + optional `#` headline overlay |
| `bars` | a comparison of 3–7 values | `#` headline + a two-column table `label \| value` (numbers) |
| `line` | a trend over time | `#` headline + a table `label \| series…` (1–3 numeric columns); lines draw in 1.2 s |
| `donut` | shares of a whole (2–6 parts) | `#` headline + a table `label \| value`; segments draw in turn |
| `mermaid` | a process or architecture | optional `#` headline + one ```` ```mermaid ```` flowchart; nodes appear in order |
| `quote` | a strong quote | `> quote` + an attribution paragraph (`— Name`) |
| `split` | text beside a picture, code or chart | headline + short text + one visual; `class: reverse` swaps sides |

Inference when `layout` is missing: table → `bars`, code → `code`, mermaid → `mermaid`,
image or video → `media`, list → `list`, otherwise `title`. State it explicitly anyway — it documents intent.

Tips: one layout per idea; vary layouts between neighbouring scenes; keep tables to ≤ 7 rows;
bar values must be plain numbers (`12`, `3.5`), units go in the headline. On `captions: burn`
videos, narrated scenes expose `--fd-caption-band` so built-in `.fd-layout` scenes reserve room
for burned subtitles automatically.

Code steps: ```` ```python {steps="1-3,4-6"} ```` highlights each line range in turn over the
scene (other lines dim); ranges outside the block fail with `FD-E007`.

Mermaid: `graph`/`flowchart` with `TD`, `LR`, `RL`, `BT`; nodes `A[box]`, `A(round)`, `A{choice}`,
`A((circle))`, `A([pill])`; links `-->`, `---`, `-.->`, `==>`, labels `-->|yes|`. Subgraphs,
styles and other diagram types fail with `FD-E008` — keep diagrams to ≤ 8 nodes.

Images and video: `![alt](photo.jpg){kenburns=in}` (`in`, `out`, `left`, `right`) slowly zooms or
pans a picture. `![alt](clip.mp4){start=2 duration=4 muted loop}` plays a clip from second 2 for
4 s; its sound is mixed in unless `muted`.

A Marp deck converts with `framedown import marp deck.md` (directives → scene directives,
presenter notes → narration); `framedown export video.md --format marp` goes the other way.
