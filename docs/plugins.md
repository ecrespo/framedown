# Writing framedown plugins

framedown finds plugins through Python entry points. A plugin is an installed distribution
that declares one or more of these groups in its `pyproject.toml`:

| Group | Protocol | Built-ins | Selected by |
| --- | --- | --- | --- |
| `framedown.layouts` | `Layout` | `title`, `list`, `stat`, `bars`, `code`, `media`, `mermaid`, `line`, `donut`, `quote`, `split` | `<!-- layout: name -->` |
| `framedown.themes` | `Theme` | `midnight` | front matter `theme:` |
| `framedown.tts` | `TTSEngine` | `tone` (and the separate `framedown-kokoro` package) | `tts:`, `--tts` |
| `framedown.translators` | `Translator` | `command` | `translate --engine` |
| `framedown.adapters` | `Adapter` | — | exporters and animation adapters |

```toml
[project.entry-points."framedown.layouts"]
callout = "my_package.layouts:CalloutLayout"
```

`framedown list layouts|themes|voices` shows what is installed. Plugins run in the render
process with the user's rights: framedown never downloads or installs them, and a cloud TTS or
translation engine (`cloud = True`) is refused unless the user opts in (`--allow-cloud`,
`FD-E502`). Keep plugins offline during render — the browser blocks every network request.

The exact contracts are in [`specs/api/framedown-api-v1.md`](../specs/api/framedown-api-v1.md)
§D; this guide shows how to use them.

## Layouts (`framedown.layouts`)

```python
class Layout(Protocol):
    name: str
    description: str
    def template(self) -> str: ...      # Jinja2 source
    def css(self) -> str: ...           # included once per page
    def animations(self, scene: Scene, timing: SceneTiming, video: Video) -> list[AnimationSpec]: ...
```

The template receives `scene`, `video`, `layout`, `kicker`, `headline`, `body` (the other
elements), `asset(src)` (a data URL for a file in the project) and `highlight(code)`. Import
`_macros.html.j2` to render elements the way the built-ins do; text is escaped by Jinja's
autoescape, and `| safe_html` is only for HTML that framedown already sanitised (`e.html`).
Every element carries `data-fd-id`, which is what enter animations target.

On videos with `captions: burn`, narrated scene `<section>` elements carry the CSS custom
property `--fd-caption-band: <N>px` (e.g. `228px` at 1080p). Layouts whose root uses the built-in
`.fd-layout` class keep their content above the band automatically through
`padding-bottom: max(6rem, var(--fd-caption-band, 0px))`; custom roots should read
`--fd-caption-band` directly so `check --render` does not report `FD-W107`.

`framedown.layouts.base.BaseLayout` fills in the boring parts (`template()` reads
`template_name` from your package, empty `css()` and `animations()`, `blocks` and `example`
for the MCP `framedown://layouts/{name}` resource). A complete layout:

```python
# layout example
from framedown.layouts.base import BaseLayout


class CalloutLayout(BaseLayout):
    name = "callout"
    description = "Headline in a highlighted box, body text below."
    blocks = "`#` headline and one paragraph."
    example = "<!-- layout: callout -->\n# Remember\nOne idea per scene.\n"

    def template(self) -> str:
        return (
            '{% import "_macros.html.j2" as m %}'
            '<div class="fd-layout fd-callout" data-layout="callout">'
            '<div class="fd-callout-box">{{ m.kicker_headline(kicker, headline) }}</div>'
            "{% for e in body %}{{ m.element(e, asset, highlight) }}{% endfor %}"
            "</div>"
        )

    def css(self) -> str:
        return ".fd-callout-box { border: .3rem solid var(--fd-accent); border-radius: var(--fd-radius); padding: 2rem; }"
```

### Animations

`animations()` returns `AnimationSpec`s that the runtime turns into paused Web Animations and
seeks frame by frame:

```python
class AnimationSpec(BaseModel):
    target: str                               # CSS selector, e.g. '[data-fd-bar="s3-e2-b1"]'
    keyframes: list[dict[str, str | float]]   # WAAPI keyframes; "offset" allowed
    start: float                              # absolute seconds in the video
    duration: float
    easing: str = "cubic-bezier(.2,.7,.2,1)"
```

Rules that keep renders deterministic and correct:

- Use the times in `timing` (`start`, `visible_end`, `transition`, `elements[*].start/end`) and
  round to frames (`round(t * video.fps) / video.fps`). Never read clocks or random numbers.
- Animations use `fill: both`. Two animations on the same property of one element override each
  other for the whole video, so give each element **one** animation per property (use keyframe
  `offset`s for several phases) or animate a child element. Enter effects already animate the
  element with `data-fd-id`.
- Animate `opacity`, `transform`, `clip-path`, `filter` or SVG `strokeDashoffset`; avoid
  layout properties.

## Themes (`framedown.themes`)

```python
class Theme(Protocol):
    name: str
    description: str
    def css(self) -> str: ...                    # defines the --fd-* custom properties
    def fonts(self) -> list[FontFile]: ...       # FontFile(family, weight, style, path)
    def code_style(self) -> dict[str, str]: ...  # Pygments token name → CSS colour
```

Define at least `--fd-bg`, `--fd-bg-image`, `--fd-surface`, `--fd-fg`, `--fd-muted`,
`--fd-accent`, `--fd-font`, `--fd-code-font`, `--fd-code-bg`, `--fd-radius`. Ship font files
inside the package (they are embedded as data URLs) under a licence that allows embedding,
such as the SIL Open Font License. See `framedown/themes/midnight/` for a complete theme.

## Text-to-speech engines (`framedown.tts`)

```python
class TTSEngine(Protocol):
    name: str
    version: str          # part of the narration cache key: bump it when output changes
    cloud: bool           # True → refused without --allow-cloud
    priority: int         # `tts: auto` picks the highest local engine
    def voices(self, lang: str | None = None) -> list[Voice]: ...
    def synthesize(self, text: str, *, voice: str | None, lang: str) -> Speech: ...
```

`Speech(wav=..., duration=..., words=[WordTiming(...)] | None)`: 48 kHz mono PCM16 WAV bytes.
Return word timings when the engine has them; otherwise framedown estimates them (`FD-W301`).
Raise `framedown.DependencyError` when a model or library is missing. The
[`framedown-kokoro`](../plugins/framedown-kokoro/) package is a complete example; it lives
apart from framedown because of its licences.

## Translators (`framedown.translators`)

```python
class Translator(Protocol):
    name: str
    cloud: bool
    def translate(self, texts: list[str], *, source: str, target: str) -> list[str]: ...
```

Return exactly one text per input, in order, or raise `framedown.TranslationError` (`FD-E402`).
Without writing Python, the built-in `command` translator runs any program configured in
`framedown.toml` (`[translate] command = ["my-tool", "--json"]`): it receives
`{"source", "target", "texts"}` as JSON on stdin and prints `{"texts": [...]}`.

## Adapters (`framedown.adapters`)

```python
class Adapter(Protocol):
    name: str
    kind: Literal["export", "animation"]
    def export(self, video: Video, timeline: Timeline, out: Path) -> Path: ...
```

An export adapter writes files under `out` (already confined to the project root) and returns
the main file. `framedown.compile.compile_html(video, timeline, resolve=...)` gives you the
same self-contained page the renderer uses.

## Testing a plugin

```python
from framedown import loads, plan
from framedown.plugins import get_layout

video = loads("<!-- layout: callout -->\n# Remember\nOne idea per scene.\n")
assert plan(video).scenes[0].layout == "callout"
```

Render a short draft (`framedown render video.md --quality draft`) and look at frames with
`framedown snapshot video.md --at s1.mid` before publishing the plugin.
