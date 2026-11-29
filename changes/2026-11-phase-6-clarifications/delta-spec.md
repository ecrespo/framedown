# Delta spec — API A.5 (v1.7)

## ADDED — A.5.1 Mermaid subset (REQ-FMT-014, ADR-008)
- Header: `graph` or `flowchart` followed by `TD`, `TB`, `LR`, `RL` or `BT`.
- Nodes: `A`, `A[text]`, `A(text)`, `A{text}`, `A((text))`, `A([text])`.
- Edges: `-->`, `---`, `-.->`, `==>`; labels `A -->|text| B` or `A -- text --> B`; chains
  `A --> B --> C`. Statements end at a newline or `;`; `%%` starts a comment.
- Any other diagram type, or a statement such as `subgraph`, `classDef`, `class`, `style`,
  `linkStyle`, `click`, fails with `FD-E008` at the statement's line.
- A diagram is limited to 10 000 characters and 100 nodes (`FD-E008`; added by the Phase 6
  security review).

## ADDED — A.5.2 Code steps on screen (REQ-FMT-013)
The time from the end of the code block's enter to the scene's visible end is split into equal
windows, one per step in order. During a step's window its lines have opacity 1 and the other
lines 0.35 (0.25 s fades). Before the first window all lines are fully visible.

## ADDED — A.5.3 Ken Burns (A.5 `kenburns`)
`kenburns` (or `kenburns=in`) scales an image 1 → 1.15, `out` 1.15 → 1, `left`/`right` pans by
5 % at scale 1.15; linear, from the scene start to its visible end.

## ADDED — A.5.4 Video attributes (REQ-FMT-011)
`start` and `duration` are seconds ≥ 0 (`duration` > 0); `muted` and `loop` are flags. Invalid
values fail with `FD-E013`. Unless `muted`, the clip's audio is mixed into the soundtrack.
