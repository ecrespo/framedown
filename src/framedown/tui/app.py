"""Textual app: scenes, diagnostics, validate / snapshot / render (REQ-CLI-012)."""

from pathlib import Path
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.widgets import DataTable, Footer, Header, ProgressBar, Static

from framedown import api
from framedown.render.progress import ProgressEvent
from framedown.spec.errors import FormatError, FramedownError
from framedown.spec.models import Diagnostic, Video


class FramedownApp(App[None]):
    TITLE = "framedown"
    CSS = """
    #scenes { height: 1fr; }
    #diagnostics { height: auto; max-height: 12; border: round $primary; padding: 0 1; }
    #status { height: 1; padding: 0 1; }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("v", "validate", "Validate"),
        Binding("s", "snapshot", "Snapshot scene"),
        Binding("r", "render", "Render"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, path: Path) -> None:
        super().__init__()
        self.path = path
        self.video: Video | None = None
        self.status_text = ""
        self.diagnostics_text = ""

    def compose(self) -> ComposeResult:
        yield Header()
        yield DataTable(id="scenes", cursor_type="row", zebra_stripes=True)
        yield Static(id="diagnostics")
        yield ProgressBar(id="progress", total=100, show_eta=False)
        yield Static(id="status")
        yield Footer()

    def on_mount(self) -> None:
        self.sub_title = str(self.path)
        table = self.query_one("#scenes", DataTable)
        table.add_columns("scene", "start", "duration", "layout")
        self.reload()

    # -- helpers -------------------------------------------------------------------------
    def set_status(self, text: str) -> None:
        self.status_text = text
        self.query_one("#status", Static).update(text)

    def show_diagnostics(self, diagnostics: list[Diagnostic]) -> None:
        lines = [str(d) for d in diagnostics] or ["no problems"]
        self.diagnostics_text = "\n".join(lines)
        self.query_one("#diagnostics", Static).update(self.diagnostics_text)

    def reload(self) -> None:
        table = self.query_one("#scenes", DataTable)
        table.clear()
        try:
            self.video = api.load(self.path)
            timeline = api.plan(self.video)
        except FormatError as err:
            self.video = None
            self.show_diagnostics(err.diagnostics)
            self.set_status("invalid file")
            return
        for scene in timeline.scenes:
            table.add_row(scene.id, f"{scene.start:.2f}", f"{scene.duration:.2f}", scene.layout, key=scene.id)
        self.show_diagnostics(api.validate(self.path))
        self.set_status(
            f"{len(timeline.scenes)} scenes · {timeline.duration:.2f} s · {timeline.frames} frames"
        )

    def _selected_scene(self) -> str | None:
        table = self.query_one("#scenes", DataTable)
        if table.row_count == 0:
            return None
        return str(table.get_row_at(table.cursor_row)[0])

    # -- actions -------------------------------------------------------------------------
    def action_validate(self) -> None:
        self.reload()
        if self.video is not None:
            problems = api.validate(self.path)
            self.show_diagnostics(problems)
            self.set_status("validate: " + (f"{len(problems)} diagnostics" if problems else "no problems"))

    def action_snapshot(self) -> None:
        scene = self._selected_scene()
        if self.video is None or scene is None:
            return
        video = self.video
        self.set_status(f"snapshot {scene}.mid …")

        def work() -> None:
            try:
                paths = api.snapshot(video, [f"{scene}.mid"], out_dir=self.path.parent)
            except FramedownError as err:
                self.call_from_thread(self.set_status, err.text)
                return
            self.call_from_thread(self.set_status, "snapshot: " + ", ".join(str(p) for p in paths))

        self.run_worker(work, thread=True, exclusive=True, group="snapshot")

    def action_render(self) -> None:
        if self.video is None:
            return
        video = self.video
        bar = self.query_one("#progress", ProgressBar)
        self.set_status("render …")

        def on_progress(event: ProgressEvent) -> None:
            if event.frames:
                self.call_from_thread(bar.update, total=event.frames, progress=event.frame)
            self.call_from_thread(self.set_status, f"render: {event.stage} {event.frame}/{event.frames}")

        def work() -> None:
            try:
                result = api.render(video, progress=on_progress)
            except FramedownError as err:
                self.call_from_thread(self.set_status, err.text)
                return
            self.call_from_thread(self.set_status, "rendered: " + ", ".join(str(p) for p in result.outputs))

        self.run_worker(work, thread=True, exclusive=True, group="render")
