# Changelog

All notable changes to `framedown` and `framedown-kokoro` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/). Both packages share one version.

## [0.1.0] - 2026-11-29

First public release. Markdown video format version `framedown: 1`.

### Added
- **Render pipeline:** Markdown → validated model → timeline → HTML with paused WAAPI
  animations → deterministic Chromium BeginFrame capture → ffmpeg (MP4, WebM, GIF); parallel
  workers; draft quality; `framedown` CLI and Python API (`load`, `plan`, `render`, …).
- **Layouts and themes:** title, list, stat, code (with steps), image, video, quote, split,
  line and donut charts, Mermaid flowcharts; transitions, enter effects, Ken Burns; `midnight` theme
  and style overrides.
- **Agents:** MCP server (`framedown mcp`) with validate, plan, check, snapshot, render,
  translate and more; bundled agent skill (`framedown skills install`); `check` rules for
  on-screen density, narration rate and overflow; container image for the MCP server.
- **Audio:** TTS plugin protocol with the built-in `tone` engine; `duration: auto`; music with
  ducking; SRT/VTT captions and burned captions.
- **Languages:** `i18n/<lang>.yaml` catalogs, translator plugins, `framedown translate`, one file
  per language or one file with an audio and subtitle track per language, `sync: longest`.
- **Tools:** live preview, `framedown tui`, `init`, `list`, `export` (HyperFrames, HTML player,
  Marp), `import marp`.
- **Docs:** user guide, four example videos, agent skills for Claude Code, Claude Desktop
  (`framedown.zip`) and other agents.
- **framedown-kokoro 0.1.0:** Kokoro-82M voices as a separate TTS plugin (`--tts kokoro`).

### Changed (since the pre-release snapshots)
- `framedown import marp`: slides with presenter notes get `duration: auto`, so they last as
  long as their narration (REQ-EXP-005).

[0.1.0]: https://github.com/ecrespo/framedown/releases/tag/v0.1.0
