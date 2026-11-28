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

Inference when `layout` is missing: list → `list`, code → `code`, table → `bars`,
image → `media`, otherwise `title`. State it explicitly anyway — it documents intent.

Tips: one layout per idea; vary layouts between neighbouring scenes; keep tables to ≤ 7 rows;
bar values must be plain numbers (`12`, `3.5`), units go in the headline.
