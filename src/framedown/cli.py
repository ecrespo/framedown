"""Command-line interface (Typer + Rich), API §B."""

import json
import os
import subprocess
import sys
from collections.abc import Callable, Mapping
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Any, Protocol

import typer
from rich.console import Console
from rich.progress import BarColumn, Progress, TaskProgressColumn, TextColumn, TimeRemainingColumn
from rich.table import Table

from framedown import __version__, api
from framedown.parse.frontmatter import parse_size
from framedown.render import ProgressEvent
from framedown.spec.errors import DependencyError, FormatError, FramedownError, SecurityError
from framedown.spec.models import Diagnostic, Video
from framedown.spec.schema import video_json_schema

app = typer.Typer(name="framedown", help="Write Markdown, render video.", no_args_is_help=True)

ExistingFile = Annotated[
    Path, typer.Argument(exists=True, dir_okay=False, readable=True, help="Video Markdown file.")
]
JsonFlag = Annotated[bool, typer.Option("--json", help="Print one JSON document on stdout.")]


class _TTY(Protocol):
    def isatty(self) -> bool: ...


def use_rich(stream: _TTY, env: Mapping[str, str]) -> bool:
    """Rich styling only on an interactive terminal without NO_COLOR (REQ-CLI-013)."""
    return stream.isatty() and "NO_COLOR" not in env


def _err_console() -> Console | None:
    return Console(stderr=True) if use_rich(sys.stderr, os.environ) else None


def _print_diagnostics(diagnostics: list[Diagnostic]) -> None:
    console = _err_console()
    for diag in diagnostics:
        if console is None:
            typer.echo(str(diag), err=True)
        else:
            color = {"error": "red", "warning": "yellow"}.get(diag.severity, "cyan")
            where = f"{diag.file or '<string>'}:{diag.line}" if diag.line else (diag.file or "<string>")
            console.print(
                f"[bold]{where}[/]: [{color}]{diag.severity}[{diag.code}][/]: {diag.message}", highlight=False
            )


def _fail(error: FramedownError) -> typer.Exit:
    if isinstance(error, FormatError):
        _print_diagnostics(error.diagnostics)
    else:
        typer.echo(f"error: {error.text}", err=True)
    return typer.Exit(error.exit_code)


def _guard[T](action: Callable[[], T]) -> T:
    try:
        return action()
    except FramedownError as error:
        raise _fail(error) from None
    except KeyboardInterrupt:
        typer.echo("interrupted", err=True)
        raise typer.Exit(130) from None


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"framedown {__version__}")
        raise typer.Exit(0)


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option(
            "--version", callback=_version_callback, is_eager=True, help="Show the version and exit."
        ),
    ] = False,
) -> None:
    """Write Markdown, render video."""


@app.command()
def validate(file: ExistingFile, as_json: JsonFlag = False) -> None:
    """Validate a video file; exit 1 when it has errors."""
    diagnostics = _guard(lambda: api.validate(file))
    if as_json:
        typer.echo(json.dumps([d.model_dump() for d in diagnostics], ensure_ascii=False, indent=2))
    else:
        _print_diagnostics(diagnostics)
    if any(d.severity == "error" for d in diagnostics):
        raise typer.Exit(1)


@app.command()
def check(
    file: ExistingFile,
    strict: Annotated[bool, typer.Option("--strict", help="Fail on warnings too.")] = False,
    render: Annotated[bool, typer.Option("--render", help="Also run browser checks (overflow).")] = False,
    as_json: JsonFlag = False,
) -> None:
    """Check content density, narration rate, files and (with --render) overflow."""
    findings = _guard(lambda: api.check(file, render=render))
    failing = {"error", "warning"} if strict else {"error"}
    ok = not any(d.severity in failing for d in findings)
    if as_json:
        typer.echo(
            json.dumps(
                {"ok": ok, "findings": [d.model_dump() for d in findings]}, ensure_ascii=False, indent=2
            )
        )
    else:
        _print_diagnostics(findings)
    if not ok:
        raise typer.Exit(1)


def _load(file: Path) -> Video:
    return _guard(lambda: api.load(file))


@app.command()
def plan(
    file: ExistingFile,
    as_json: JsonFlag = False,
    lang: Annotated[str | None, typer.Option(help="Output language.")] = None,
) -> None:
    """Print the timeline: scenes, starts, durations and transitions."""
    video = _load(file)
    timeline = _guard(lambda: api.plan(video, lang=lang))
    data = api.plan_json(timeline)
    if as_json:
        typer.echo(json.dumps(data, ensure_ascii=False, indent=2))
        return
    table = Table(title=f"{timeline.title} · {timeline.width}x{timeline.height} · {timeline.fps} fps")
    for column in ("scene", "layout", "start", "duration", "transition"):
        table.add_column(column)
    for scene in timeline.scenes:
        transition = (
            f"{scene.transition.name} {scene.transition.duration:g}s" if scene.transition.duration else "—"
        )
        table.add_row(scene.id, scene.layout, f"{scene.start:g}s", f"{scene.duration:g}s", transition)
    table.caption = f"total {timeline.duration:g}s · {timeline.frames} frames"
    Console(force_terminal=use_rich(sys.stdout, os.environ), width=100).print(table)


def _overrides(video: Video, fps: int | None, size: str | None) -> Video:
    update: dict[str, Any] = {}
    if fps is not None:
        update["fps"] = fps
    if size is not None:
        try:
            update["width"], update["height"] = parse_size(size)
        except ValueError as err:
            raise typer.BadParameter(str(err), param_hint="--size") from None
    return Video.model_validate({**video.model_dump(), **update}) if update else video


@app.command()
def render(
    file: ExistingFile,
    output: Annotated[
        Path | None, typer.Option("-o", "--output", help="Output file (.mp4, .webm, .gif).")
    ] = None,
    quality: Annotated[str, typer.Option(help="draft or final.")] = "final",
    workers: Annotated[int, typer.Option(min=1, help="Parallel browser workers.")] = 1,
    fps: Annotated[int | None, typer.Option(min=1, max=120, help="Override the frame rate.")] = None,
    size: Annotated[str | None, typer.Option(help="Override the size (16:9, 9:16, 1:1, WxH).")] = None,
    lang: Annotated[str | None, typer.Option(help="Output language(s), comma-separated.")] = None,
    mode: Annotated[str, typer.Option(help="files (one video per language) or tracks (one file).")] = "files",
    tts: Annotated[str | None, typer.Option(help="TTS engine for narration (auto, tone, kokoro, …).")] = None,
    allow_cloud: Annotated[bool, typer.Option(help="Allow cloud TTS/translation engines.")] = False,
    as_json: JsonFlag = False,
) -> None:
    """Render the video to a file."""
    if quality not in {"draft", "final"}:
        raise typer.BadParameter("expected draft or final", param_hint="--quality")
    if mode not in {"files", "tracks"}:
        raise typer.BadParameter("expected files or tracks", param_hint="--mode")
    langs = _langs(lang) if lang else None
    video = _overrides(_load(file), fps, size)
    console = _err_console()

    def run() -> api.RenderResult:
        if console is None:
            return api.render(
                video,
                output=output,
                quality=quality,  # type: ignore[arg-type]
                workers=workers,
                langs=langs,
                mode=mode,  # type: ignore[arg-type]
                tts=tts,
                allow_cloud=allow_cloud,
            )
        columns = (TextColumn("{task.description}"), BarColumn(), TaskProgressColumn(), TimeRemainingColumn())
        with Progress(*columns, console=console, transient=True) as bar:
            task = bar.add_task("compile", total=None)

            def on_progress(event: ProgressEvent) -> None:
                bar.update(task, description=event.stage, completed=event.frame, total=event.frames)

            return api.render(
                video,
                output=output,
                quality=quality,  # type: ignore[arg-type]
                workers=workers,
                progress=on_progress,
                langs=langs,
                mode=mode,  # type: ignore[arg-type]
                tts=tts,
                allow_cloud=allow_cloud,
            )

    result = _guard(run)
    if as_json:
        payload = {
            "outputs": [str(p) for p in result.outputs],
            "duration": result.duration,
            "frames": result.frames,
        }
        typer.echo(json.dumps(payload))
    else:
        for path in result.outputs:
            typer.echo(str(path))


@app.command()
def snapshot(
    file: ExistingFile,
    at: Annotated[
        str, typer.Option(help="Times: seconds or aliases (s2, s2.mid, s2.in, s2.end), comma-separated.")
    ],
    out_dir: Annotated[Path, typer.Option("--out-dir", help="Directory for the PNG files.")] = Path("."),
    lang: Annotated[str | None, typer.Option(help="Output language.")] = None,
) -> None:
    """Write PNG frames at the given times."""
    video = _load(file)
    times: list[str | float | int] = [t.strip() for t in at.split(",") if t.strip()]
    for path in _guard(lambda: api.snapshot(video, times, out_dir=out_dir, lang=lang)):
        typer.echo(str(path))


class ExportFormat(StrEnum):
    hyperframes = "hyperframes"
    html = "html"
    marp = "marp"


@app.command()
def export(
    file: ExistingFile,
    fmt: Annotated[
        ExportFormat, typer.Option("--format", help="hyperframes, html or marp.")
    ] = ExportFormat.html,
    output: Annotated[Path | None, typer.Option("-o", "--output", help="Output directory.")] = None,
) -> None:
    """Export a HyperFrames composition or a standalone HTML player."""
    video = _load(file)
    typer.echo(str(_guard(lambda: api.export(video, fmt.value, output=output))))


@app.command()
def init(
    directory: Annotated[Path, typer.Argument(help="Project directory.")] = Path("."),
    template: Annotated[str, typer.Option(help="Template name.")] = "explainer",
    force: Annotated[bool, typer.Option("--force", help="Overwrite existing files.")] = False,
) -> None:
    """Create video.md and framedown.toml from a template."""
    for path in _guard(lambda: api.init(directory, template=template, force=force)):
        typer.echo(str(path))


class ListKind(StrEnum):
    layouts = "layouts"
    themes = "themes"
    voices = "voices"


@app.command("list")
def list_(
    kind: Annotated[ListKind, typer.Argument(help="layouts, themes or voices.")],
    lang: Annotated[str | None, typer.Option(help="Language filter (voices).")] = None,
    as_json: JsonFlag = False,
) -> None:
    """List installed layouts, themes or voices."""
    if kind is ListKind.layouts:
        entries = api.list_layouts()
    elif kind is ListKind.themes:
        entries = api.list_themes()
    else:
        entries = api.list_voices(lang)
    if as_json:
        typer.echo(json.dumps({kind.value: entries}, ensure_ascii=False, indent=2))
        return
    for entry in entries:
        name = entry.get("name") or entry.get("id")
        typer.echo(f"{name}\t{entry.get('description') or entry.get('lang') or ''}")


def _langs(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


@app.command()
def translate(
    file: ExistingFile,
    to: Annotated[str, typer.Option("--to", help="Target languages, comma-separated (from `languages`).")],
    engine: Annotated[str | None, typer.Option(help="Translator (default: [translate] engine).")] = None,
    allow_cloud: Annotated[bool, typer.Option(help="Allow cloud translators.")] = False,
    as_json: JsonFlag = False,
) -> None:
    """Fill i18n/<lang>.yaml with machine translations; human-edited entries are kept."""
    video = _load(file)
    updates = _guard(lambda: api.translate(video, _langs(to), engine=engine, allow_cloud=allow_cloud))
    if as_json:
        payload = [
            {"lang": u.lang, "path": str(u.path), "filled": u.filled, "kept_human": u.kept_human}
            for u in updates
        ]
        typer.echo(json.dumps({"updated": payload}))
        return
    for u in updates:
        typer.echo(f"{u.path}  filled {u.filled}, kept {u.kept_human}")


@app.command()
def preview(
    file: ExistingFile,
    port: Annotated[int, typer.Option(min=1, max=65535, help="Port to listen on.")] = 8765,
    host: Annotated[
        str, typer.Option(help="Interface; keep 127.0.0.1 unless you trust the network.")
    ] = "127.0.0.1",
    lang: Annotated[str | None, typer.Option(help="Output language.")] = None,
) -> None:
    """Serve a live preview with a scrubber; the page reloads when the file changes."""
    try:
        from framedown.preview.server import serve  # noqa: PLC0415
    except ImportError:
        raise _fail(
            DependencyError('the preview needs the extra: pip install "framedown[preview]"')
        ) from None
    if host not in {"127.0.0.1", "localhost", "::1"}:
        typer.echo(f"warning: serving on {host}; the preview has no authentication", err=True)
    typer.echo(f"framedown preview: http://{host}:{port}/  (Ctrl+C to stop)", err=True)
    serve(file, host=host, port=port, lang=lang)


@app.command()
def tui(file: ExistingFile) -> None:
    """Open the terminal UI: scenes, diagnostics, validate (v), snapshot (s), render (r)."""
    try:
        from framedown.tui.app import FramedownApp  # noqa: PLC0415
    except ImportError:
        raise _fail(
            DependencyError('the terminal UI needs the extra: pip install "framedown[tui]"')
        ) from None
    FramedownApp(file).run()


import_app = typer.Typer(help="Convert other formats to framedown.", no_args_is_help=True)
app.add_typer(import_app, name="import")


@import_app.command("marp")
def import_marp(
    file: ExistingFile,
    output: Annotated[
        Path | None, typer.Option("-o", "--output", help="Output .md (default <stem>.framedown.md).")
    ] = None,
    force: Annotated[bool, typer.Option(help="Replace an existing output file.")] = False,
) -> None:
    """Convert a Marp deck: directives to scene directives, presenter notes to narration."""
    try:
        path = api.import_marp(file, output=output, force=force)
    except FramedownError as err:
        raise _fail(err) from None
    typer.echo(str(path))


voices_app = typer.Typer(help="Audition TTS voices.", no_args_is_help=True)
app.add_typer(voices_app, name="voices")


@voices_app.command("preview")
def voices_preview(
    text: Annotated[str, typer.Option(help="Text to speak.")],
    voice: Annotated[str | None, typer.Option(help="Voice id (see `framedown list voices`).")] = None,
    lang: Annotated[str, typer.Option(help="Language code.")] = "en",
    tts: Annotated[str | None, typer.Option(help="TTS engine (default: [tts] engine, auto).")] = None,
    output: Annotated[Path, typer.Option("-o", "--output", help="WAV file to write.")] = Path("preview.wav"),
    allow_cloud: Annotated[bool, typer.Option(help="Allow cloud TTS engines.")] = False,
    as_json: JsonFlag = False,
) -> None:
    """Synthesize TEXT to a WAV file and print its path and duration."""
    preview = _guard(
        lambda: api.tts_preview(
            text, output=output, voice=voice, lang=lang, engine=tts, allow_cloud=allow_cloud
        )
    )
    if as_json:
        typer.echo(json.dumps({"path": str(preview.path), "duration": preview.duration}))
    else:
        typer.echo(f"{preview.path}  {preview.duration:.2f}s")


skills_app = typer.Typer(help="Manage the bundled agent skill.", no_args_is_help=True)
app.add_typer(skills_app, name="skills")


@skills_app.command("install")
def skills_install(
    dest: Annotated[
        Path | None, typer.Option(help="Destination (default ~/.claude/skills/framedown).")
    ] = None,
    force: Annotated[bool, typer.Option("--force", help="Overwrite a modified copy.")] = False,
) -> None:
    """Install the framedown agent skill."""
    from framedown.skills.install import install_skill  # noqa: PLC0415

    result = _guard(lambda: install_skill(dest, force=force))
    if not result.changed:
        typer.echo(f"{result.path} is up to date (unchanged)", err=True)
    typer.echo(str(result.path))


@app.command()
def mcp(
    http: Annotated[bool, typer.Option("--http", help="Serve streamable HTTP instead of stdio.")] = False,
    host: Annotated[str, typer.Option(help="HTTP bind address.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(help="HTTP port.")] = 8000,
    root: Annotated[Path, typer.Option(help="Project root; every path is confined to it.")] = Path("."),
) -> None:
    """Run the framedown MCP server."""

    def serve() -> None:
        try:
            from framedown.mcp import create_server  # noqa: PLC0415
        except ImportError:
            raise DependencyError('the MCP server needs the extra: pip install "framedown[mcp]"') from None
        server = create_server(root)
        if http:
            from framedown.mcp.security import extra_hosts, local_only  # noqa: PLC0415

            extra = extra_hosts(host)
            server.run(
                transport="http", host=host, port=port, show_banner=False, middleware=local_only(extra)
            )
        else:
            server.run(transport="stdio", show_banner=False)

    _guard(serve)


@app.command()
def schema(out: Annotated[Path | None, typer.Option("--out", help="Write to a file.")] = None) -> None:
    """Print the JSON Schema of the video model."""
    text = video_json_schema()
    if out is None:
        typer.echo(text, nl=False)
    else:
        out.write_text(text, encoding="utf-8")


@app.command()
def install() -> None:
    """Install the Chromium headless shell used for rendering."""
    proc = subprocess.run(
        [sys.executable, "-m", "playwright", "install", "chromium", "--only-shell"], check=False
    )
    if proc.returncode != 0:
        raise typer.Exit(3)


def doctor_checks() -> dict[str, bool]:
    from framedown.encode import find_ffmpeg  # noqa: PLC0415
    from framedown.plugins import available, get_theme  # noqa: PLC0415
    from framedown.render import BrowserSession, in_thread  # noqa: PLC0415

    def chromium() -> bool:
        def launch() -> bool:
            with BrowserSession(64, 64):
                return True

        try:
            return in_thread(launch)
        except FramedownError:
            return False

    def ffmpeg() -> bool:
        try:
            find_ffmpeg()
        except DependencyError:
            return False
        return True

    def fonts() -> bool:
        return all(
            f.path.is_file() for name in available("framedown.themes") for f in get_theme(name).fonts()
        )

    return {"chromium": chromium(), "ffmpeg": ffmpeg(), "fonts": fonts()}


@app.command()
def doctor(as_json: JsonFlag = False) -> None:
    """Check Chromium, ffmpeg and fonts."""
    checks = doctor_checks()
    status = {name: "ok" if ok else "missing" for name, ok in checks.items()}
    if as_json:
        typer.echo(json.dumps(status))
    else:
        for name, value in status.items():
            typer.echo(f"{name}: {value}")
    if not all(checks.values()):
        raise typer.Exit(3)


__all__ = ["SecurityError", "app", "doctor_checks", "use_rich"]


if __name__ == "__main__":  # python -m framedown.cli
    app()
