# framedown-kokoro

[Kokoro](https://github.com/hexgrad/kokoro) voices for [framedown](../../README.md).

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu   # optional: CPU-only, no NVIDIA wheels
pip install framedown-kokoro
framedown list voices --json
framedown render video.md            # tts: auto now picks kokoro
```

Languages: `en` (American), `en-GB`, `es`, `fr`, `it`, `pt` (Brazilian), `hi`, `ja`, `zh`.
The model (~330 MB) downloads from Hugging Face on first use; renders after that are offline.

Kokoro outputs 24 kHz; the engine resamples to framedown's 48 kHz. English returns word timings;
other languages let framedown align captions (`framedown[captions]`) or estimate them (`FD-W301`).

**Licensing:** read [`NOTICE`](NOTICE) — this package pulls GPL-3.0 espeak-ng and, with default
torch wheels on Linux, proprietary NVIDIA libraries. That is why it is not part of framedown.
