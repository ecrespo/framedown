# Proposal — Kokoro as a separate plugin package

**Status:** Approved 2026-11-28 by the owner (chose "Paquete aparte") · folded into PRD v1.3,
technical design (ADR-004) and `pyproject.toml`.

## Why
Resolving `kokoro>=0.9.4` on Linux pulls `torch` with NVIDIA proprietary wheels
(`nvidia-cublas`, `nvidia-cudnn-cu13`, …) and `espeakng-loader`, which ships the espeak-ng
library (GPL-3.0). Constitution Art. 3 forbids GPL code in framedown, and the `voice` extra
would make `pip install "framedown[all]"` install it.

## What
- framedown keeps the TTS plugin protocol and the deterministic built-in `tone` engine.
- Kokoro ships as its own distribution, `framedown-kokoro` (source in `plugins/framedown-kokoro/`,
  Apache-2.0 code, entry point `framedown.tts: kokoro`), with its own NOTICE about the
  GPL/NVIDIA dependencies it pulls. It is never a dependency or extra of `framedown`.
- The `voice` extra is removed; `all` no longer includes it.
- `tts: auto` picks the installed non-cloud plugin engine with the highest `priority`
  (Kokoro declares 100), and `tone` only when explicitly requested; with narration and no
  engine, exit 3 suggesting `pip install framedown-kokoro` or `--tts tone`.
