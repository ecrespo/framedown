# Proposal — error codes for runtime failures

**Status:** Approved 2026-11-28 (owner pre-approval for autonomous implementation) · folded into API §A.6.

API §C requires every MCP tool error to start with an `FD-` code, and data model §2.8 stores
`RenderJob.error` as `FD-Exxx: …`. The code table (§A.6) only covers input and security errors,
so a missing ffmpeg, a failed encode, a cancelled render or an unknown job id had no code.

Add four codes in a new `FD-E6xx` block (runtime). No existing code changes meaning.
