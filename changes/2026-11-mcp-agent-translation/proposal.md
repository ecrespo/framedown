# Proposal — MCP translation by the connected agent

**Status:** Approved 2026-11-28 by the owner ("El agente traduce") · folded into PRD v1.4 and API v1.5.

## Why
REQ-I18N-006 and REQ-MCP-007 required MCP translation through client *sampling*. The MCP
2026-07-28 protocol deprecates server-initiated sampling (SEP-2577) and has no back-channel for
it (SEP-2322); fastmcp 4 no longer exposes it and recommends calling a model directly. Clients
on the current protocol could not translate at all.

## What
- MCP `translate {path, to}` syncs the catalogs (REQ-I18N-001) and returns, per language, the
  entries that need text: `{lang, path, pending: [{id, kind, source}]}`. It never calls a model.
- New MCP tool `apply_translations {path, lang, entries: [{id, text}]}` writes the agent's texts
  as `origin: machine` entries (with `machine_hash`), under the same protection rules as
  REQ-I18N-002, and returns `{lang, path, filled, kept_human, unknown}`.
- The agent (the client's own model) translates between the two calls — no API keys, any protocol.
- CLI/Python translation is unchanged (translator plugins, `command` translator).
