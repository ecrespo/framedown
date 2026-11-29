"""MCP resources and prompts (API §C.4)."""

import re
from importlib.resources import files
from pathlib import Path
from typing import TYPE_CHECKING

from fastmcp import FastMCP
from fastmcp.exceptions import PromptError, ResourceError

from framedown.plugins import available, get_layout, get_theme
from framedown.spec.errors import FramedownError
from framedown.spec.schema import video_json_schema

if TYPE_CHECKING:
    from framedown.mcp.server import Project

SKILL = Path(str(files("framedown.skills") / "framedown"))
EXAMPLES = Path(str(files("framedown.examples")))
DOCUMENT_LIMIT = 20_000
LOOP = (
    "Follow the framedown loop: write video.md → validate → plan → check (strict) → snapshot the middle of "
    "every scene and of every transition and look at the images → render with quality='draft' → render final. "
    "Keep ≤ 12 on-screen words per scene and narration near 2.5 words per second."
)


def spec_markdown() -> str:
    fmt = (SKILL / "references" / "format.md").read_text(encoding="utf-8")
    return f"{fmt}\n\n## JSON Schema of the video model\n\n```json\n{video_json_schema()}```\n"


def layout_markdown(name: str) -> str:
    try:
        layout = get_layout(name)
    except FramedownError as exc:
        raise ResourceError(exc.text) from None
    lines = [f"# Layout: {name}", "", layout.description, ""]
    blocks = getattr(layout, "blocks", "")
    if blocks:
        lines += ["## Expects", "", blocks, ""]
    example = getattr(layout, "example", "")
    if example:
        lines += ["## Example", "", "```markdown", example.rstrip("\n"), "```", ""]
    return "\n".join(lines)


_TOKEN = re.compile(r"^\s*(--fd-[a-z0-9-]+)\s*:\s*([^;]+);", re.M)


def theme_markdown(name: str) -> str:
    try:
        theme = get_theme(name)
    except FramedownError as exc:
        raise ResourceError(exc.text) from None
    lines = [
        f"# Theme: {name}",
        "",
        theme.description,
        "",
        "## Tokens",
        "",
        "| Token | Value |",
        "| --- | --- |",
    ]
    lines += [f"| `{token}` | `{' '.join(value.split())}` |" for token, value in _TOKEN.findall(theme.css())]
    lines += ["", "## Fonts", "", "| Family | Weight | Style | License |", "| --- | --- | --- | --- |"]
    lines += [f"| {f.family} | {f.weight} | {f.style} | {f.license} |" for f in theme.fonts()]
    lines += [
        "",
        "Override colors and fonts per video with `style:` in the front matter, or per scene with `bg`, `color`, `accent`, `font`.",
    ]
    return "\n".join(lines) + "\n"


def example_markdown(name: str) -> str:
    path = EXAMPLES / f"{name}.md"
    if not re.fullmatch(r"[a-z_]+", name) or not path.is_file():
        names = ", ".join(sorted(p.stem for p in EXAMPLES.glob("*.md")))
        raise ResourceError(f"FD-E012: unknown example {name!r}; available: {names}")
    return path.read_text(encoding="utf-8")


def register_content(mcp: FastMCP, project: Project) -> None:
    @mcp.resource("framedown://spec", mime_type="text/markdown")
    def spec() -> str:
        """The framedown Markdown format and the JSON Schema of the video model."""
        return spec_markdown()

    @mcp.resource("framedown://layouts/{name}", mime_type="text/markdown")
    def layout(name: str) -> str:
        """A layout: description, expected blocks and an example scene."""
        return layout_markdown(name)

    @mcp.resource("framedown://themes/{name}", mime_type="text/markdown")
    def theme(name: str) -> str:
        """A theme: CSS tokens and fonts."""
        return theme_markdown(name)

    @mcp.resource("framedown://examples/{name}", mime_type="text/markdown")
    def example(name: str) -> str:
        """A complete example video: reference_demo, explainer, narrated, multilingual."""
        return example_markdown(name)

    @mcp.prompt
    def video_from_topic(
        topic: str, duration_s: int = 60, audience: str = "general", lang: str = "en"
    ) -> str:
        """Plan and produce a video about a topic."""
        layouts = ", ".join(available("framedown.layouts"))
        return (
            f"Make a {duration_s}-second video about: {topic}\n"
            f"Audience: {audience}. Language of all on-screen text and narration: {lang} (set `lang: {lang}`).\n\n"
            f"Read framedown://spec first. Outline 1 idea per scene (4–6 s each, about {max(1, duration_s // 5)} scenes), "
            f"choosing layouts from: {layouts}. Start the project with init if video.md does not exist.\n\n{LOOP}\n"
            "Report the output path and the snapshot paths you reviewed."
        )

    @mcp.prompt
    def video_from_document(path: str, duration_s: int = 90, lang: str = "en") -> str:
        """Turn a document in the project into a video."""
        try:
            source = project.path(path)
            text = source.read_text(encoding="utf-8")[:DOCUMENT_LIMIT]
        except FramedownError as exc:
            raise PromptError(exc.text) from None
        except OSError as exc:
            raise PromptError(f"FD-E012: cannot read {path}: {exc.strerror}") from None
        return (
            f"Make a {duration_s}-second video (language: {lang}) from the document {path}. "
            "Pick the 5–10 ideas that matter most; one scene each; numbers become `stat` or `bars` scenes.\n\n"
            f"{LOOP}\n\n--- document ---\n{text}\n--- end of document ---"
        )

    @mcp.prompt
    def video_from_marp(path: str) -> str:
        """Convert a Marp deck into a framedown video."""
        return (
            f"Convert the Marp deck {path} into a framedown video.md in the same folder. "
            "Keep the slide order; each slide becomes a scene separated by `---`. Replace Marp directives "
            "(`marp: true`, `paginate`, `<!-- _class: … -->`) with framedown front matter and scene directives "
            "(layout, duration, transition); move speaker notes into `> [!SAY]` narration. Cut slides with more than "
            f"12 words into several scenes.\n\n{LOOP}"
        )
