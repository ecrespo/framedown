# framedown examples

Each folder is a self-contained project: a `video.md` (or a Marp `deck.md`), its assets and its
translation catalogs (`i18n/<lang>.yaml`). Every example validates and checks clean; the test
suite makes sure of it. The [user guide](../docs/guide.md) explains each feature they use.

Run the commands from the repository root. Output paths are relative to the example's folder,
so `-o out/tour.mp4` writes `examples/01-framedown-tour/out/tour.mp4`; git ignores every `out/`. Narrated examples need a TTS engine: `--tts tone` (built in, a tone per
word) works everywhere; install `framedown-kokoro` for real voices and drop the flag.

| Example | What it shows | Render |
| --- | --- | --- |
| [01 · framedown tour](01-framedown-tour/) | A narrated tour of framedown itself: install, write, check, render, captions, languages. English source, Spanish catalog. | `framedown render examples/01-framedown-tour/video.md --lang en,es -o out/tour.mp4` |
| [02 · feature showcase](02-feature-showcase/) | Every layout, code steps, a Mermaid flowchart, bar/line/donut charts, a quote, Ken Burns, an embedded clip and captions burned into the frames. Assets are generated (Mandelbrot set). | `framedown render examples/02-feature-showcase/video.md -o out/showcase.mp4` |
| [03 · multilingual tracks](03-multilingual-tracks/) | Spanish source with English and French catalogs; one MP4 with an audio and a subtitle track per language (the frames show the source language; switch tracks in your player). | `framedown render examples/03-multilingual-tracks/video.md --lang es,en,fr --mode tracks -o out/water.mp4` |
| [04 · Marp deck](04-marp-deck/) | A Marp deck (`deck.md`) with presenter notes: import it, and the notes become narration. Render the imported `out/video.md` afterwards (its `-o` is relative to `out/`). | `framedown import marp examples/04-marp-deck/deck.md -o out/video.md` then `framedown render examples/04-marp-deck/out/video.md -o deck.mp4` |
