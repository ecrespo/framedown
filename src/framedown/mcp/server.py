"""FastMCP server (API §C): tools, resources, prompts; every path confined to the root."""

import asyncio
import functools
import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Any, Literal

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.tools import ToolResult
from fastmcp.utilities.types import Image
from mcp.types import TextContent
from pydantic import BaseModel, Field

from framedown import api
from framedown.config import Config, load_config
from framedown.i18n.translate import apply_texts, check_targets, pending
from framedown.jobs import JobManager
from framedown.parse.loader import loads
from framedown.render import ProgressEvent
from framedown.security import confine
from framedown.spec.errors import FormatError, FramedownError
from framedown.spec.models import Diagnostic, Video

TOOLS = (
    "validate",
    "plan",
    "check",
    "snapshot",
    "render",
    "render_status",
    "cancel_render",
    "translate",
    "apply_translations",
    "list_layouts",
    "list_themes",
    "list_voices",
    "tts_preview",
    "export",
    "init",
)
INSTRUCTIONS = (
    "framedown turns Markdown into video. Loop: validate → plan → check → snapshot (mid-scene and each "
    "transition) → render with quality='draft' → render final. Read framedown://spec for the format. "
    "Paths are relative to the project root."
)
SOURCE_NAME = "source.md"

PathArg = Annotated[str | None, Field(description="Video file, relative to the project root.")]
SourceArg = Annotated[str | None, Field(description="Video Markdown text (instead of path).")]
LangArg = Annotated[str | None, Field(description="Output language (source language or one in `languages`).")]


class TranslationText(BaseModel):
    id: str
    text: str


def _usage(message: str) -> ToolError:
    return ToolError(f"FD-E013: {message}")


def tool_errors[**P, R](fn: Callable[P, R]) -> Callable[P, R]:
    """Turn framedown errors into MCP tool errors whose text starts with the code."""

    @functools.wraps(fn)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return fn(*args, **kwargs)
        except FramedownError as exc:
            raise ToolError(exc.text) from None

    return wrapper


class Project:
    """Root-confined access to the project for one server."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.jobs = JobManager()

    def config(self) -> Config:
        return load_config(self.root).model_copy(update={"root": self.root})

    def path(self, ref: str | Path) -> Path:
        return confine(ref, self.root, base=self.root)

    def rel(self, path: Path) -> str:
        return path.resolve().relative_to(self.root).as_posix()

    def source(self, path: str | None, source: str | None) -> tuple[Path, str | None]:
        if (path is None) == (source is None):
            raise _usage("give exactly one of `path` or `source`")
        if path is not None:
            resolved = self.path(path)
            if not resolved.is_file():
                raise FormatError(
                    [Diagnostic(code="FD-E012", severity="error", message=f"file not found: {path}")]
                )
            return resolved, None
        return self.root / SOURCE_NAME, source

    def video(self, path: str | None, source: str | None = None) -> Video:
        file, text = self.source(path, source)
        if text is None:
            return api.load(file)
        return loads(text, base_dir=self.root, file=SOURCE_NAME)


def _diagnostics(items: list[Diagnostic]) -> list[dict[str, Any]]:
    return [d.model_dump() for d in items]


def create_server(root: Path | str = ".") -> FastMCP:
    project = Project(Path(root))
    mcp = FastMCP("framedown", instructions=INSTRUCTIONS)

    @mcp.tool
    @tool_errors
    def validate(path: PathArg = None, source: SourceArg = None) -> dict[str, Any]:
        """Parse a video and report diagnostics (errors and warnings) with file, line and scene."""
        file, text = project.source(path, source)
        diagnostics = api.validate(file, text=text)
        valid = not any(d.severity == "error" for d in diagnostics)
        scenes, duration = 0, 0.0
        if valid:
            video = project.video(path, source)
            timeline = api.plan(video)
            scenes, duration = len(timeline.scenes), timeline.duration
        return {
            "valid": valid,
            "diagnostics": _diagnostics(diagnostics),
            "scenes": scenes,
            "duration": duration,
        }

    @mcp.tool
    @tool_errors
    def plan(path: PathArg = None, source: SourceArg = None, lang: LangArg = None) -> dict[str, Any]:
        """Timeline of the video: scenes with start, duration, frames, transition and elements."""
        return api.plan_json(api.plan(project.video(path, source), lang=lang))

    @mcp.tool
    @tool_errors
    def check(
        path: PathArg = None, source: SourceArg = None, strict: bool = False, render: bool = False
    ) -> dict[str, Any]:
        """Content checks: words on screen, narration rate, missing files, overflow (render=true)."""
        file, text = project.source(path, source)
        findings = api.check(file, text=text, render=render)
        failing = {"error", "warning"} if strict else {"error"}
        return {"ok": not any(d.severity in failing for d in findings), "findings": _diagnostics(findings)}

    @mcp.tool
    @tool_errors
    def snapshot(
        path: Annotated[str, Field(description="Video file, relative to the project root.")],
        at: Annotated[
            list[float | str], Field(description="Seconds, or scene aliases: s2, s2.mid, s2.in, s2.end.")
        ],
        lang: LangArg = None,
        out_dir: str = ".framedown/snapshots",
    ) -> ToolResult:
        """PNG frames at the given times; returns their paths and the images."""
        video = project.video(path)
        target = project.path(out_dir)
        timeline = api.plan(video, lang=lang)
        from framedown.render.snapshot import resolve_times  # noqa: PLC0415

        times = resolve_times(list(at), timeline)
        paths = api.snapshot(video, list(at), out_dir=target, config=project.config(), lang=lang)
        images = [{"at": t, "path": project.rel(p)} for t, p in zip(times, paths, strict=True)]
        content: list[Any] = [TextContent(type="text", text=json.dumps({"images": images}))]
        content += [Image(path=p).to_image_content() for p in paths]
        return ToolResult(content=content, structured_content={"images": images})

    @mcp.tool
    async def render(
        path: Annotated[str, Field(description="Video file, relative to the project root.")],
        ctx: Context,
        output: str | None = None,
        quality: Literal["draft", "final"] = "final",
        lang: Annotated[
            str | list[str] | None, Field(description="Output language, or several languages.")
        ] = None,
        mode: Literal["files", "tracks"] | None = None,
        workers: int = 1,
        tts: Annotated[str | None, Field(description="TTS engine for narration (default auto).")] = None,
    ) -> dict[str, Any]:
        """Start a background render; returns a job id. Poll render_status; progress is notified."""
        try:
            video = project.video(path)
            config = project.config()
            langs = [lang] if isinstance(lang, str) else lang
            api.check_render(video, langs, mode or "files")
            target = project.path(output) if output else None
        except FramedownError as exc:
            raise ToolError(exc.text) from None
        token = _progress_token(ctx)
        on_progress = _notifier(ctx, token, asyncio.get_running_loop()) if token is not None else None
        job = project.jobs.submit(
            video,
            on_progress=on_progress,
            output=target,
            quality=quality,
            workers=workers,
            config=config,
            langs=langs,
            mode=mode or "files",
            tts=tts,
        )
        return {"job_id": job.id, "status": job.status}

    @mcp.tool
    @tool_errors
    def render_status(job_id: str) -> dict[str, Any]:
        """State of a render job: queued, running, done, failed or cancelled, with progress."""
        return _job_json(project, project.jobs.status(job_id).model_dump())

    @mcp.tool
    @tool_errors
    def cancel_render(job_id: str) -> dict[str, Any]:
        """Cancel a render job; the partial output is deleted."""
        project.jobs.cancel(job_id)
        return _job_json(project, project.jobs.wait(job_id, timeout=2).model_dump())

    @mcp.tool
    @tool_errors
    def translate(
        path: Annotated[str, Field(description="Video file, relative to the project root.")],
        to: Annotated[list[str], Field(description="Target languages (from the video's `languages`).")],
    ) -> dict[str, Any]:
        """Sync i18n/<lang>.yaml and return the entries that need a translation. Translate each
        `source` yourself, then call apply_translations with {id, text} pairs."""
        video = project.video(path)
        updated = []
        for lang in check_targets(video, to):
            _, catalog_file, todo = pending(video, lang)
            updated.append(
                {
                    "lang": lang,
                    "path": project.rel(catalog_file),
                    "pending": [{"id": s.id, "kind": s.kind, "source": s.text} for s in todo],
                }
            )
        return {"updated": updated}

    @mcp.tool
    @tool_errors
    def apply_translations(
        path: Annotated[str, Field(description="Video file, relative to the project root.")],
        lang: Annotated[str, Field(description="Target language.")],
        entries: Annotated[list[TranslationText], Field(description="Translated texts by entry id.")],
    ) -> dict[str, Any]:
        """Write translations as machine entries; entries marked human or edited by hand are kept."""
        video = project.video(path)
        update = apply_texts(video, lang, {e.id: e.text for e in entries})
        return {
            "lang": update.lang,
            "path": project.rel(update.path),
            "filled": update.filled,
            "kept_human": update.kept_human,
            "unknown": update.unknown,
        }

    @mcp.tool
    @tool_errors
    def list_layouts() -> dict[str, Any]:
        """Installed layouts with a description."""
        return {"layouts": api.list_layouts()}

    @mcp.tool
    @tool_errors
    def list_themes() -> dict[str, Any]:
        """Installed themes with a description."""
        return {"themes": api.list_themes()}

    @mcp.tool
    @tool_errors
    def list_voices(lang: str | None = None, engine: str | None = None) -> dict[str, Any]:
        """Voices of the installed TTS engines, optionally for one language."""
        return {"voices": api.list_voices(lang, engine)}

    @mcp.tool
    @tool_errors
    def tts_preview(
        text: str, voice: str | None = None, lang: str | None = None, engine: str | None = None
    ) -> dict[str, Any]:
        """Synthesize a short text to a WAV file to audition a voice; returns its path and duration."""
        digest = hashlib.sha256(repr((text, voice, lang, engine)).encode()).hexdigest()[:12]
        target = project.path(f".framedown/previews/preview-{digest}.wav")
        preview = api.tts_preview(
            text, output=target, voice=voice, lang=lang or "en", engine=engine, config=project.config()
        )
        return {"path": project.rel(preview.path), "duration": preview.duration}

    @mcp.tool
    @tool_errors
    def export(
        path: Annotated[str, Field(description="Video file, relative to the project root.")],
        format: Literal["hyperframes", "html", "marp"],
        output: str | None = None,
    ) -> dict[str, Any]:
        """Export a HyperFrames composition or a standalone HTML player."""
        video = project.video(path)
        target = project.path(output) if output else None
        written = api.export(video, format, output=target, config=project.config())
        return {"path": project.rel(written)}

    @mcp.tool
    @tool_errors
    def init(dir: str = ".", template: str = "explainer", force: bool = False) -> dict[str, Any]:
        """Create video.md and framedown.toml from a template."""
        files = api.init(project.path(dir), template=template, force=force)
        return {"files": [project.rel(p) for p in files]}

    from framedown.mcp.content import register_content  # noqa: PLC0415

    register_content(mcp, project)
    return mcp


def _job_json(project: Project, job: dict[str, Any]) -> dict[str, Any]:
    outputs = []
    for out in job["outputs"]:
        path = Path(out)
        outputs.append(project.rel(path) if path.resolve().is_relative_to(project.root) else out)
    return {**job, "outputs": outputs}


def _progress_token(ctx: Context) -> str | int | None:
    request = ctx.request_context
    meta = getattr(getattr(request, "_srctx", None), "meta", None) if request is not None else None
    if meta is None:
        meta = getattr(request, "meta", None)
    if meta is None:
        return None
    token = meta.get("progress_token") if isinstance(meta, dict) else getattr(meta, "progressToken", None)
    return token if isinstance(token, str | int) else None


def _notifier(
    ctx: Context, token: str | int, loop: asyncio.AbstractEventLoop
) -> Callable[[ProgressEvent], None]:
    session = ctx.session

    def notify(event: ProgressEvent) -> None:
        coro = session.send_progress_notification(
            progress_token=token, progress=float(event.frame), total=float(event.frames), message=event.stage
        )
        try:
            asyncio.run_coroutine_threadsafe(coro, loop)
        except RuntimeError:  # loop closed: the client went away; render_status stays authoritative
            coro.close()

    return notify
