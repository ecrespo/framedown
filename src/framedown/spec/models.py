"""Pydantic models of the framedown data model (specs/data-model/framedown-schema.md)."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TransitionName = Literal["fade", "slide", "wipe", "zoom", "cut"]
EnterName = Literal["rise", "blur", "zoom", "wipe", "none"]
ElementKind = Literal["heading", "paragraph", "list", "code", "table", "image", "video", "html", "mermaid"]
Role = Literal["kicker", "headline", "body", "quote"]
Severity = Literal["error", "warning", "info"]
PositiveSeconds = Annotated[float, Field(gt=0)]
Duration = PositiveSeconds | Literal["auto"]

TRANSITIONS: tuple[str, ...] = ("fade", "slide", "wipe", "zoom", "cut")
ENTERS: tuple[str, ...] = ("rise", "blur", "zoom", "wipe", "none")
DEFAULT_TRANSITION_SECONDS = 0.5


class FDModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Transition(FDModel):
    name: TransitionName = "fade"
    duration: float = Field(DEFAULT_TRANSITION_SECONDS, ge=0)

    @model_validator(mode="before")
    @classmethod
    def _cut_is_instant(cls, data: Any) -> Any:
        if isinstance(data, dict) and data.get("name") == "cut":
            return {**data, "duration": 0.0}
        return data


class Style(FDModel):
    background: str | None = None
    color: str | None = None
    accent: str | None = None
    font: str | None = None
    code_font: str | None = None
    font_scale: float | None = Field(None, ge=0.5, le=2.0)

    def merged(self, other: Style) -> Style:
        """Return a style where the fields set in ``other`` override this one."""
        return self.model_copy(update=other.model_dump(exclude_none=True))


class Music(FDModel):
    src: str
    volume: float = Field(0.25, ge=0, le=4)
    duck: float = Field(0.3, ge=0, le=1)
    fade_out: float = Field(1.0, ge=0)


class Narration(FDModel):
    id: str
    lang: str
    text: str
    line: int


class ListItem(FDModel):
    id: str
    text: str
    html: str
    line: int
    attrs: dict[str, str] = Field(default_factory=dict)
    classes: list[str] = Field(default_factory=list)
    enter: EnterName | None = None
    at: float | None = None


class CodeBlock(FDModel):
    lang: str = ""
    source: str
    steps: list[tuple[int, int]] = Field(default_factory=list)


class Table(FDModel):
    header: list[str]
    rows: list[list[str]]
    row_lines: list[int]


class Element(FDModel):
    id: str
    kind: ElementKind
    line: int
    role: Role | None = None
    level: int | None = None
    text: str = ""
    html: str = ""
    items: list[ListItem] = Field(default_factory=list)
    code: CodeBlock | None = None
    table: Table | None = None
    src: str | None = None
    alt: str = ""
    attrs: dict[str, str] = Field(default_factory=dict)
    classes: list[str] = Field(default_factory=list)
    enter: EnterName | None = None
    at: float | None = Field(None, ge=0)


class Scene(FDModel):
    id: str
    index: int = Field(ge=1)
    line: int = Field(ge=1)
    layout: str
    duration: Duration = 5.0
    transition: Transition = Transition()
    enter: EnterName = "rise"
    classes: list[str] = Field(default_factory=list)
    style: Style = Style()
    elements: list[Element] = Field(default_factory=list)
    narration: dict[str, Narration] = Field(default_factory=dict)
    extra: dict[str, str] = Field(default_factory=dict)


def _check_dimension(value: int) -> int:
    if value % 2 or not 16 <= value <= 7680:
        raise ValueError("must be an even number between 16 and 7680")
    return value


class Video(FDModel):
    version: Literal[1] = 1
    title: str = ""
    width: int = 1920
    height: int = 1080
    fps: int = Field(30, ge=1, le=120)
    theme: str = "midnight"
    transition: Transition = Transition()
    duration: Duration = 5.0
    enter: EnterName = "rise"
    style: Style = Style()
    lang: str = Field("en", pattern=r"^[a-z]{2,3}(-[A-Za-z0-9]+)*$")
    languages: list[str] = Field(default_factory=list)
    voice: str | None = None
    voices: dict[str, str] = Field(default_factory=dict)
    tts: str = "auto"
    music: Music | None = None
    captions: Literal["off", "on", "burn"] = "on"
    sync: Literal["independent", "longest"] = "independent"
    seed: int = 0
    scenes: list[Scene] = Field(min_length=1)
    source_path: str | None = None
    base_dir: str = "."

    @field_validator("width", "height")
    @classmethod
    def _dims(cls, value: int) -> int:
        return _check_dimension(value)

    @model_validator(mode="before")
    @classmethod
    def _source_language_first(cls, data: Any) -> Any:
        if isinstance(data, dict):
            lang = data.get("lang", "en")
            langs = list(data.get("languages") or [])
            return {**data, "languages": [lang] + [x for x in langs if x != lang]}
        return data


class Diagnostic(FDModel):
    code: str
    severity: Severity
    message: str
    file: str | None = None
    line: int | None = None
    scene: str | None = None

    def __str__(self) -> str:
        where = f"{self.file or '<string>'}:{self.line}" if self.line else (self.file or "<string>")
        return f"{where}: {self.severity}[{self.code}]: {self.message}"


# --- timeline -------------------------------------------------------------------------


class AnimationSpec(FDModel):
    target: str
    keyframes: list[dict[str, str | float]]
    start: float
    duration: float = Field(ge=0)
    easing: str = "cubic-bezier(.2,.7,.2,1)"


class WordTiming(FDModel):
    word: str
    start: float
    end: float


class Clip(FDModel):
    kind: Literal["narration", "music", "video-audio"]
    src: str
    start: float
    duration: float
    offset: float = 0.0
    volume: float = 1.0
    lang: str | None = None
    words: list[WordTiming] = Field(default_factory=list)


class CaptionCue(FDModel):
    """One subtitle cue (data model §2.9)."""

    index: int = Field(ge=1)
    start: float = Field(ge=0)
    end: float
    lines: list[str] = Field(min_length=1, max_length=2)
    lang: str

    @model_validator(mode="after")
    def _check(self) -> CaptionCue:
        if self.end <= self.start:
            raise ValueError("cue end must be after its start")
        if any(len(line) > 42 for line in self.lines):
            raise ValueError("cue lines must be at most 42 characters")
        return self


class TransitionTiming(FDModel):
    name: TransitionName
    duration: float
    start: float
    end: float


class ElementTiming(FDModel):
    id: str
    kind: ElementKind
    role: Role | None = None
    enter: EnterName
    start: float
    end: float


class SceneTiming(FDModel):
    id: str
    index: int
    layout: str
    start: float
    duration: float
    end: float
    start_frame: int
    end_frame: int
    visible_end: float
    transition: TransitionTiming
    narration: Clip | None = None
    elements: list[ElementTiming] = Field(default_factory=list)


class Timeline(FDModel):
    title: str
    width: int
    height: int
    fps: int
    duration: float
    frames: int
    lang: str
    scenes: list[SceneTiming]
    animations: list[AnimationSpec] = Field(default_factory=list)
    audio: list[Clip] = Field(default_factory=list)
