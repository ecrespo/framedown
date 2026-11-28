"""Command-line interface (Typer)."""

from typing import Annotated

import typer

from framedown import __version__

app = typer.Typer(name="framedown", help="Write Markdown, render video.", no_args_is_help=True)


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
