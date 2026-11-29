# Proposal — Rich output and a Textual TUI for the CLI

| Field | Value |
| --- | --- |
| Date | 2026-11-28 |
| Requested by | Project owner (chat: "la implementación del cli usa la librería tui" → "Rich + Textual") |
| Status | Approved (owner) |

## Why
Authors run long renders from a terminal. Styled diagnostics (file:line with the offending
source line), tables for `plan`/`list`, and a live progress bar make the CLI easier to read.
An interactive full-screen view (scenes, timeline, render progress, diagnostics) helps people
iterate on a video without leaving the terminal.

## What changes
- **Rich** (MIT) becomes an explicit core dependency (it's already a Typer dependency).
  Human-readable CLI output (diagnostics, tables, progress) is rendered with Rich on a TTY.
  Plain text is used when stdout/stderr is not a TTY or `NO_COLOR` is set; `--json` output is
  unchanged (exactly one JSON document on stdout).
- **Textual** (MIT) becomes an optional extra `tui`, included in `all`. New command
  `framedown tui FILE` opens an interactive app with the scene list, the plan/timeline, the
  diagnostics, and actions to validate, snapshot and render with live progress.

## Impact
PRD §6.12 (new REQ-CLI-012, REQ-CLI-013), REQ-PKG-002 (core deps + extra), API §B,
technical design §3.2 (module `tui/`). License: both MIT, allowed by Art. 3.
