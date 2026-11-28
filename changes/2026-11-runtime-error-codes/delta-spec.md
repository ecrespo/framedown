# Delta spec — runtime error codes

## API §A.6 — ADDED rows

| Code | Meaning |
| --- | --- |
| FD-E600 | Missing dependency (Chromium, ffmpeg, optional extra or engine) — CLI exit 3 |
| FD-E601 | Render or encode failure — CLI exit 4 |
| FD-E602 | Render cancelled — CLI exit 130 |
| FD-E603 | Unknown render job id |

## Data model §2.8 — MODIFIED
`error`: `FD-Exxx: message`, where `xxx` comes from §A.6 (including the `6xx` block).
