# Delta Spec — 2026-11-guide-examples

## ADDED — PRD §5.1 roadmap row
| Phase | Version | Scope |
| --- | --- | --- |
| 7 · Docs | 1.0 | User guide (`docs/guide.md`), example projects under `examples/` (framedown tour, feature showcase, multilingual tracks, Marp deck), README links |

## ADDED — PRD §6.19 DOC — User guide and examples
| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-DOC-001 | MUST | 7 | THE SYSTEM SHALL ship `docs/guide.md` with sections on installing, writing a video, checking it, rendering, narration and captions, several languages, Marp, and the examples; every `framedown <command>` the guide cites SHALL be a CLI command, and every `--option` cited with it SHALL be an option of that command. |
| REQ-DOC-002 | MUST | 7 | Every fenced `markdown` block in `docs/guide.md` that starts with front matter containing `framedown:` SHALL pass `validate` with no errors. |
| REQ-DOC-003 | MUST | 7 | THE SYSTEM SHALL ship `examples/<id>/` projects whose `video.md` passes `validate` and `check` with no errors and references only files inside its own directory, and `examples/README.md` SHALL list every example with the command that renders it. |
| REQ-DOC-004 | MUST | 7 | `examples/01-framedown-tour/video.md` SHALL be a narrated video about using framedown with scenes on installing, writing the `.md`, validating and snapshotting, rendering, captions and languages; its `i18n/es.yaml` SHALL have a current, non-empty text for every translatable element; WHEN it is rendered with `--lang en,es --tts tone`, THE SYSTEM SHALL write one MP4, one SRT and one VTT per language. |
| REQ-DOC-005 | MUST | 7 | `examples/04-marp-deck/deck.md` SHALL be a Marp deck that `framedown import marp` converts into a file that passes `validate`, and `README.md` SHALL link to `docs/guide.md` and `examples/`. |
| REQ-DOC-006 | SHOULD | 7 | THE SYSTEM's examples SHALL together use every built-in layout, code steps, a Mermaid diagram, Ken Burns, burned captions and the `tracks` output mode. |

## ADDED — PRD §6.15 EXP (found while writing the Marp example)
| ID | Pri | Ph | Acceptance criterion |
| --- | --- | --- | --- |
| REQ-EXP-005 | SHOULD | 7 | WHEN `import marp` converts a slide that has presenter notes, THE SYSTEM SHALL give its scene `duration: auto`, so the scene lasts as long as the narration made from the notes. |

## PRD change history
| 2026-11-29 | 1.5 | Delta `changes/2026-11-guide-examples` folded: Phase 7 · Docs, REQ-DOC-001…006, REQ-EXP-005. |
