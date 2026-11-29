"""Element enter schedule and animation specs (REQ-TL-005, technical design §3.3 step 4)."""

from framedown.spec.models import AnimationSpec, Element, ElementTiming, Scene, SceneTiming
from framedown.timeline.effects import (
    ENTER_DURATION,
    ENTER_EASING,
    LEAD_FACTOR,
    STAGGER,
    TRANSITION_EASING,
    enter_keyframes,
    transition_keyframes,
)


def selector(element_id: str) -> str:
    return f'[data-fd-id="{element_id}"]'


def _animates(element: Element) -> bool:
    return not (element.kind == "html" and element.html.lstrip().lower().startswith("<style"))


class _SceneScheduler:
    def __init__(self, scene: Scene, timing: SceneTiming, fps: int) -> None:
        self.scene = scene
        self.timing = timing
        self.fps = fps
        self.lead = LEAD_FACTOR * timing.transition.duration
        self.slot = 0
        self.animations: list[AnimationSpec] = []

    def q(self, t: float) -> float:
        return round(t * self.fps) / self.fps

    def window(self, at: float | None) -> tuple[float, float]:
        local = at if at is not None else self.lead + self.slot * STAGGER
        self.slot += 1
        duration = min(ENTER_DURATION, self.timing.duration)
        local = min(local, self.timing.duration - duration)
        start = self.q(self.timing.start + max(0.0, local))
        return start, start + self.q(duration)

    def animate(self, target: str, effect: str, at: float | None) -> tuple[float, float]:
        if effect == "none":
            return self.timing.start, self.timing.start
        start, end = self.window(at)
        self.animations.append(
            AnimationSpec(
                target=selector(target),
                keyframes=enter_keyframes(effect),
                start=start,
                duration=end - start,
                easing=ENTER_EASING,
            )
        )
        return start, end

    def element(self, element: Element) -> ElementTiming:
        effect = element.enter or self.scene.enter
        if element.kind == "list" and element.items:
            spans = [self.animate(item.id, item.enter or effect, item.at) for item in element.items]
            start, end = spans[0][0], max(s[1] for s in spans)
        else:
            start, end = self.animate(element.id, effect, element.at)
        return ElementTiming(
            id=element.id, kind=element.kind, role=element.role, enter=effect, start=start, end=end
        )


KENBURNS_SCALE = "scale(1.15)"
KENBURNS_MOVES: dict[str, tuple[str, str]] = {
    "in": ("scale(1)", KENBURNS_SCALE),
    "out": (KENBURNS_SCALE, "scale(1)"),
    "left": (f"{KENBURNS_SCALE} translateX(5%)", f"{KENBURNS_SCALE} translateX(-5%)"),
    "right": (f"{KENBURNS_SCALE} translateX(-5%)", f"{KENBURNS_SCALE} translateX(5%)"),
}


def kenburns(scene: Scene, timing: SceneTiming) -> list[AnimationSpec]:
    """Slow zoom or pan of images with ``kenburns`` over the scene's visible span (API A.5.3)."""
    out: list[AnimationSpec] = []
    for element in scene.elements:
        value = element.attrs.get("kenburns")
        if element.kind != "image" or value is None:
            continue
        first, last = KENBURNS_MOVES.get("in" if value == "true" else value, KENBURNS_MOVES["in"])
        out.append(
            AnimationSpec(
                target=f'[data-fd-kenburns="{element.id}"]',
                keyframes=[{"transform": first}, {"transform": last}],
                start=timing.start,
                duration=timing.visible_end - timing.start,
                easing="linear",
            )
        )
    return out


def schedule_scene(scene: Scene, timing: SceneTiming, fps: int) -> tuple[SceneTiming, list[AnimationSpec]]:
    scheduler = _SceneScheduler(scene, timing, fps)
    elements = [scheduler.element(e) for e in scene.elements if _animates(e)]
    animations = list(scheduler.animations) + kenburns(scene, timing)
    transition = timing.transition
    if transition.duration > 0 and transition.name != "cut":
        animations.insert(
            0,
            AnimationSpec(
                target=f'[data-scene="{scene.id}"]',
                keyframes=transition_keyframes(transition.name),
                start=transition.start,
                duration=transition.duration,
                easing=TRANSITION_EASING,
            ),
        )
    return timing.model_copy(update={"elements": elements}), animations
