# Delta spec — MCP translation by the connected agent

## PRD — MODIFIED
| ID | Priority | Phase | Requirement (EARS) |
| --- | --- | --- | --- |
| REQ-I18N-006 | MUST | 4 | THE SYSTEM SHALL load translators from the entry-point group `framedown.translators` and ship a `command` translator (a configured external process speaking JSON on stdin/stdout); through MCP, the connected agent translates without API keys (REQ-MCP-007). |
| REQ-MCP-007 | MUST | 4 | WHEN `translate` is called through MCP, THE SYSTEM SHALL sync the catalogs and return each language's pending entries `{id, kind, source}`; WHEN `apply_translations` is called, THE SYSTEM SHALL write the given texts as machine entries, never modifying entries protected by REQ-I18N-002. |
| REQ-MCP-001 | MUST | 2 | THE SYSTEM SHALL expose the tools `validate, plan, check, snapshot, render, render_status, cancel_render, translate, apply_translations, list_layouts, list_themes, list_voices, tts_preview, export, init`, with input and output JSON schemas as in API §C. |

## PRD §5.1 — MODIFIED row
| 4 · Multilingual | 0.4 | `i18n/<lang>.yaml`, `translate` (translator plugins; MCP: the agent translates), voices per language, `sync: longest`, … |

## API §C.2 — MODIFIED / ADDED rows
| `translate` | `{path, to: str[]}` | `{updated: [{lang, path, pending: [{id, kind, source}]}]}` |
| `apply_translations` | `{path, lang, entries: [{id, text}]}` | `{lang, path, filled: int, kept_human: int, unknown: str[]}` |
