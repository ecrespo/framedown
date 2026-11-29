"""Scene timing, quantization and transitions (technical design §3.3)."""

import math
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from framedown.spec.models import (
    AnimationSpec,
    Clip,
    Diagnostic,
    SceneTiming,
    Timeline,
    TransitionTiming,
    Video,
    WordTiming,
)
from framedown.timeline.elements import schedule_scene

NARRATION_LEAD = 0.3  # narration starts this long after the scene (REQ-AUD-004)
NARRATION_TAIL = 0.5  # silence kept after narration in `duration: auto` scenes (REQ-TL-006)


class NarrationSource(Protocol):
    @property
    def path(self) -> Path: ...
    @property
    def duration(self) -> float: ...
    @property
    def words(self) -> list[WordTiming]: ...


def auto_duration(audio_seconds: float, fps: int) -> float:
    """``a + 0.3 + 0.5`` rounded up to a whole frame."""
    return math.ceil(round((audio_seconds + NARRATION_LEAD + NARRATION_TAIL) * fps, 9)) / fps


def quantize(t: float, fps: int) -> float:
    """Round a time to the nearest frame: round(t · fps) / fps (constitution Art. 4)."""
    return round(t * fps) / fps


def _frames(seconds: float, fps: int) -> int:
    return round(seconds * fps)


def _scene_seconds(
    video: Video,
    index: int,
    durations: Mapping[str, float] | None,
    narration: Mapping[str, NarrationSource],
    diagnostics: list[Diagnostic],
) -> float:
    scene = video.scenes[index]
    if durations and scene.id in durations:
        return durations[scene.id]
    if scene.duration == "auto" and scene.id in narration:
        return auto_duration(narration[scene.id].duration, video.fps)
    if scene.duration == "auto":
        fallback = video.duration if isinstance(video.duration, float) else 5.0
        if scene.narration:  # speech not synthesized yet (validate, check, plan): not a mistake
            return fallback
        diagnostics.append(
            Diagnostic(
                code="FD-W202",
                severity="warning",
                message=f"duration: auto without narration; using {fallback:g}s",
                file=video.source_path,
                line=scene.line,
                scene=scene.id,
            )
        )
        return fallback
    return float(scene.duration)


def build_timeline(
    video: Video,
    *,
    durations: Mapping[str, float] | None = None,
    narration: Mapping[str, NarrationSource] | None = None,
    lang: str | None = None,
) -> tuple[Timeline, list[Diagnostic]]:
    """Compute scene timings. ``durations`` overrides scene durations; ``narration`` (per scene id)
    sets ``duration: auto`` scenes and places narration clips."""
    fps = video.fps
    narration = narration or {}
    diagnostics: list[Diagnostic] = []
    frame_counts = [
        max(1, _frames(_scene_seconds(video, i, durations, narration, diagnostics), fps))
        for i in range(len(video.scenes))
    ]
    transition_frames: list[int] = []
    for i, scene in enumerate(video.scenes):
        if i == 0:
            transition_frames.append(0)
            continue
        wanted = _frames(scene.transition.duration, fps)
        allowed = min(wanted, frame_counts[i - 1], frame_counts[i])
        if allowed < wanted:
            diagnostics.append(
                Diagnostic(
                    code="FD-W201",
                    severity="warning",
                    message=f"transition {scene.transition.name} clamped to {allowed / fps:g}s",
                    file=video.source_path,
                    line=scene.line,
                    scene=scene.id,
                )
            )
        transition_frames.append(allowed)
    scenes: list[SceneTiming] = []
    start_frame = 0
    for i, scene in enumerate(video.scenes):
        end_frame = start_frame + frame_counts[i]
        next_overlap = transition_frames[i + 1] if i + 1 < len(video.scenes) else 0
        t_frames = transition_frames[i]
        scenes.append(
            SceneTiming(
                id=scene.id,
                index=scene.index,
                layout=scene.layout,
                start=start_frame / fps,
                duration=frame_counts[i] / fps,
                end=end_frame / fps,
                start_frame=start_frame,
                end_frame=end_frame,
                visible_end=(end_frame + next_overlap) / fps,
                transition=TransitionTiming(
                    name=scene.transition.name,
                    duration=t_frames / fps,
                    start=start_frame / fps,
                    end=(start_frame + t_frames) / fps,
                ),
            )
        )
        start_frame = end_frame
    audio: list[Clip] = []
    for i, scene in enumerate(video.scenes):
        source = narration.get(scene.id)
        if source is not None:
            clip = Clip(
                kind="narration",
                src=str(source.path),
                start=scenes[i].start + NARRATION_LEAD,
                duration=source.duration,
                lang=lang or video.lang,
                words=list(source.words),
            )
            scenes[i] = scenes[i].model_copy(update={"narration": clip})
            audio.append(clip)
    animations: list[AnimationSpec] = []
    for i, scene in enumerate(video.scenes):
        scenes[i], scene_animations = schedule_scene(scene, scenes[i], fps)
        animations.extend(scene_animations)
    audio += video_clips(video, scenes)
    timeline = Timeline(
        title=video.title,
        width=video.width,
        height=video.height,
        fps=fps,
        duration=start_frame / fps,
        frames=start_frame,
        lang=lang or video.lang,
        scenes=scenes,
        animations=animations,
        audio=audio,
    )
    return timeline, diagnostics


def video_clips(video: Video, scenes: list[SceneTiming]) -> list[Clip]:
    """Audio of unmuted video elements (API A.5.4), from their enter start to the scene's end."""
    clips: list[Clip] = []
    for scene, timing in zip(video.scenes, scenes, strict=True):
        for element in scene.elements:
            if element.kind != "video" or element.src is None or element.attrs.get("muted") == "true":
                continue
            enter = next((t for t in timing.elements if t.id == element.id), None)
            start = enter.start if enter else timing.start
            available = timing.visible_end - start
            wanted = float(element.attrs.get("duration", available))
            duration = min(wanted, available)
            if duration <= 0:
                continue
            clips.append(
                Clip(
                    kind="video-audio",
                    src=element.src,
                    start=start,
                    duration=duration,
                    offset=float(element.attrs.get("start", 0)),
                )
            )
    return clips
