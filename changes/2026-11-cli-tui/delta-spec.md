# Delta Spec — 2026-11-cli-tui

## MODIFIED
- **REQ-PKG-002** (MUST, Ph 0): THE SYSTEM SHALL declare core dependencies markdown-it-py,
  mdit-py-plugins, pydantic, jinja2, typer, **rich**, playwright, pyyaml, pygments and the
  extras `mcp`, `voice`, `captions`, `ffmpeg`, `preview`, **`tui`**, `all`.

## ADDED
- **REQ-CLI-012** (MUST, Ph 5): WHERE the `tui` extra is installed, WHEN `framedown tui FILE`
  runs, THE SYSTEM SHALL open a Textual app that lists the scenes with start, duration and
  layout from the plan, shows the diagnostics of `validate`, and offers the actions validate
  (key `v`), snapshot of the selected scene's midpoint (key `s`) and render (key `r`) with a
  progress bar fed by REQ-RND-007 events; IF the extra is missing, THEN THE SYSTEM SHALL exit
  with code 3 suggesting `pip install "framedown[tui]"`.
- **REQ-CLI-013** (MUST, Ph 1): WHILE stderr is a TTY and `NO_COLOR` is unset, THE SYSTEM
  SHALL render diagnostics, tables and render progress with Rich; OTHERWISE it SHALL print the
  plain formats of API §B (`path:line: error[CODE]: message`), and `--json` output SHALL stay a
  single JSON document on stdout in both cases.

## API §B additions
| Command | Arguments | Phase |
| --- | --- | --- |
| `tui FILE` | `--lang L` | 5 |
