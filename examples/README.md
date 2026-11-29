# framedown examples

Each folder is a self-contained project: a `video.md` (or a Marp `deck.md`), its assets and its
translation catalogs (`i18n/<lang>.yaml`). Every example validates and checks clean; the test
suite makes sure of it. The [user guide](../docs/guide.md) explains each feature they use.

Rendered videos go to each example's `out/` folder, which git ignores. Run the commands from
the repository root. Narrated examples need a TTS engine: `--tts tone` (built in, a tone per
word) works everywhere; install `framedown-kokoro` for real voices and drop the flag.

| Example | What it shows | Render |
| --- | --- | --- |
| [01 · framedown tour](01-framedown-tour/) | A narrated tour of framedown itself: install, write, check, render, captions, languages. English source, Spanish catalog. | `framedown render examples/01-framedown-tour/video.md --lang en,es -o examples/01-framedown-tour/out/tour.mp4` |
