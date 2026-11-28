"""Scene timing, quantization and transitions (technical design §3.3)."""

from collections.abc import Mapping

from framedown.spec.models import AnimationSpec, Diagnostic, SceneTiming, Timeline, TransitionTiming, Video
from framedown.timeline.elements import schedule_scene


def quantize(t: float, fps: int) -> float:
    """Round a time to the nearest frame: round(t · fps) / fps (constitution Art. 4)."""
    return round(t * fps) / fps


def _frames(seconds: float, fps: int) -> int:
    return round(seconds * fps)


def _scene_seconds(
    video: Video, index: int, durations: Mapping[str, float] | None, diagnostics: list[Diagnostic]
) -> float:
    scene = video.scenes[index]
    if durations and scene.id in durations:
        return durations[scene.id]
    if scene.duration == "auto":
        fallback = video.duration if isinstance(video.duration, float) else 5.0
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
    video: Video, *, durations: Mapping[str, float] | None = None
) -> tuple[Timeline, list[Diagnostic]]:
    """Compute scene timings. ``durations`` overrides scene durations (e.g. from narration audio)."""
    fps = video.fps
    diagnostics: list[Diagnostic] = []
    frame_counts = [
        max(1, _frames(_scene_seconds(video, i, durations, diagnostics), fps))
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
    animations: list[AnimationSpec] = []
    for i, scene in enumerate(video.scenes):
        scenes[i], scene_animations = schedule_scene(scene, scenes[i], fps)
        animations.extend(scene_animations)
    timeline = Timeline(
        title=video.title,
        width=video.width,
        height=video.height,
        fps=fps,
        duration=start_frame / fps,
        frames=start_frame,
        lang=video.lang,
        scenes=scenes,
        animations=animations,
    )
    return timeline, diagnostics
