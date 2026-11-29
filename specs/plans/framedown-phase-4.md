# framedown — Implementation Plan · Phase 4 · Multilingual (0.4)

| Field | Value |
| --- | --- |
| Status | Approved (owner pre-approval; MCP translation decided 2026-11-28) |
| Deltas | `changes/2026-11-mcp-agent-translation` |
| Tasks | `specs/tasks/framedown-phase-4-tasks.md` |
| Analyze | `specs/analyze/2026-11-28-phase-4.md` |

## 1. Summary
Translation catalogs `i18n/<lang>.yaml` with merge and protection rules, translator plugins
(`command` built in), `translate` (CLI/Python; MCP through the agent), localized rendering
(on-screen text, narration, voice), several languages per render as separate files or as one
file with per-language audio and subtitle tracks, and `sync: longest`.

## 2. Deliverables
| # | Deliverable | REQs |
| --- | --- | --- |
| D4.1 | Catalog: translatable ids, YAML I/O, merge (`stale:`) | I18N-001 |
| D4.2 | Translator protocol, registry, `command` translator, cloud guard | I18N-006, SEC-003 |
| D4.3 | `translate` API + CLI, protection rules | I18N-002, CLI-009 |
| D4.4 | Localized video (texts, narration, voice), `FD-W401` | I18N-003 |
| D4.5 | `render(langs, mode)`: files naming, `sync: longest`, `FD-E401` | I18N-004, I18N-005, TL-007, CLI-009 |
| D4.6 | `tracks` mux: audio + subtitles per language, ISO 639-2 tags | ENC-005, I18N-004 |
| D4.7 | MCP `translate` (pending entries) + `apply_translations`; `render` langs/mode | MCP-007, MCP-001 |
| D4.8 | Gate (G4) | I18N-*, ENC-005 |

## 3. Design notes
- **Translatable ids.** Headings/paragraphs: element id. List items: item id. Tables: header
  cells `<el>-h<j>` and non-numeric body cells `<el>-r<i>c<j>`. Narration: `<scene>-say`
  (only scenes without an inline `[!SAY:<lang>]`). Code, images, raw HTML: not translated.
- **Applying.** A deep copy of `Video`: element `text` replaced and `html` re-rendered from the
  translated text as inline Markdown (formatting the translator keeps survives); `lang` set to
  the target so `<html lang>` and voices follow.
- **Hashes.** `sha256(text)[:12]` for `source_hash` and `machine_hash`.
- **Multi-language render.** Synthesize narration for every language first; with
  `sync: longest` each scene's duration is the maximum across languages, passed to every
  timeline as `durations`. `files`: one full render per language, `<stem>.<lang>.<ext>`
  (captions `<stem>.<lang>.srt`). `tracks`: video from the source language once, one soundtrack
  and one subtitle stream per language (`mov_text` in MP4, `subrip` in MKV; WebM/GIF refused).
- **MCP.** `translate` returns pending entries; the agent translates and calls
  `apply_translations`. No sampling (deprecated in MCP 2026-07-28).

## 4. Phase gate (executable)
```
uv run pytest -m e2e tests/e2e/test_phase4_gate.py -q
```
A Spanish fixture → `translate --to en` through a `command` translator script → render
`--lang es,en --mode files` (two files, English on screen, English captions) and
`--mode tracks` with `sync: longest` (one MP4: two AAC streams tagged `spa`/`eng`, two
`mov_text` streams); human-edited entries survive a second `translate`.

## 5. Risks
| Risk | Mitigation |
| --- | --- |
| Inline formatting lost in translation | Translators get plain text; re-rendered as inline Markdown; documented |
| `mov_text` support in old ffmpeg | ffmpeg ≥ 4 has it; MKV uses `subrip` |
| Long multi-language renders | `files` reuses the speech cache; `tracks` captures frames once |

## Constitution check
Art. 3: no new dependencies. Art. 7: the `command` translator runs only the configured argv
(no shell); cloud translators need `allow_cloud`. Art. 4: catalogs are deterministic YAML (sorted ids).
