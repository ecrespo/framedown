"""Layout protocol, Jinja environment and shared rendering helpers (API §D.1)."""

from collections.abc import Callable
from importlib.resources import files
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from framedown.layouts.highlight import highlight
from framedown.mermaid import MermaidError, svg
from framedown.mermaid import parse as parse_mermaid
from framedown.spec.models import AnimationSpec, Element, Scene, SceneTiming, Video

TEMPLATES = Path(str(files("framedown.layouts") / "templates"))
AssetResolver = Callable[[str], str]


@runtime_checkable
class Layout(Protocol):
    name: str
    description: str

    def template(self) -> str: ...

    def css(self) -> str: ...

    def animations(self, scene: Scene, timing: SceneTiming, video: Video) -> list[AnimationSpec]: ...


def _environment() -> Environment:
    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=select_autoescape(default=True, default_for_string=True),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=False,
    )
    env.filters["safe_html"] = Markup
    env.filters["mermaid_svg"] = mermaid_svg
    return env


def mermaid_svg(element: Element) -> Markup:
    """SVG of a mermaid element; every label is escaped by ``framedown.mermaid.svg``."""
    source = element.code.source if element.code else ""
    try:
        return Markup(svg(parse_mermaid(source), element_id=element.id))  # noqa: S704  # nosec B704
    except MermaidError:
        return Markup("<pre><code>{}</code></pre>").format(source)


ENV = _environment()


class BaseLayout:
    name = ""
    description = ""
    blocks = ""  # what the layout expects (documentation, MCP resource)
    example = ""  # a complete scene in framedown Markdown
    template_name = ""

    def template(self) -> str:
        return (TEMPLATES / self.template_name).read_text(encoding="utf-8")

    def css(self) -> str:
        return ""

    def animations(self, scene: Scene, timing: SceneTiming, video: Video) -> list[AnimationSpec]:
        return []

    def context(self, scene: Scene, video: Video) -> dict[str, Any]:
        return {}


def split_roles(scene: Scene) -> tuple[Element | None, Element | None, list[Element]]:
    kicker = next((e for e in scene.elements if e.role == "kicker"), None)
    headline = next((e for e in scene.elements if e.role == "headline"), None)
    body = [e for e in scene.elements if e is not kicker and e is not headline]
    return kicker, headline, body


def render_scene(scene: Scene, video: Video, theme: Any, *, asset: AssetResolver) -> str:
    from framedown.plugins import get_layout  # noqa: PLC0415 - avoid an import cycle

    layout = get_layout(scene.layout)
    kicker, headline, body = split_roles(scene)
    template = ENV.from_string(layout.template())
    context: dict[str, Any] = {
        "scene": scene,
        "video": video,
        "layout": layout,
        "kicker": kicker,
        "headline": headline,
        "body": body,
        "asset": asset,
        # highlight() escapes every token itself, so its output is trusted markup.
        "highlight": lambda code: Markup(highlight(code.source, code.lang, theme)),  # noqa: S704  # nosec B704
    }
    if isinstance(layout, BaseLayout):
        context.update(layout.context(scene, video))
    return template.render(**context).strip()
