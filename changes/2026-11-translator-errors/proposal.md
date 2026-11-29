# Proposal — error code for translator failures

**Status:** Approved under the owner's standing approval for autonomous implementation (2026-11-28) · folded into API v1.6.

## Why
API §B gives `translate` exit code 4, but no code names a failed translator (process exit,
invalid JSON, wrong number of texts, timeout). Reusing `FD-E601` ("render or encode failure")
would mislead.

## What
`FD-E402` — translator failed; exit code 4. Raised as `TranslationError(FramedownError)`.
