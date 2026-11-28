"""Keyframes of enter effects (REQ-RT-006) and scene transitions (REQ-RT-005)."""

Keyframes = list[dict[str, str | float]]

ENTER_DURATION = 0.6
STAGGER = 0.15
LEAD_FACTOR = 0.5
ENTER_EASING = "cubic-bezier(.2,.7,.2,1)"
TRANSITION_EASING = "linear"

_ENTER: dict[str, Keyframes] = {
    "rise": [{"opacity": 0, "transform": "translateY(40px)"}, {"opacity": 1, "transform": "none"}],
    "blur": [{"opacity": 0, "filter": "blur(12px)"}, {"opacity": 1, "filter": "none"}],
    "zoom": [{"opacity": 0, "transform": "scale(0.8)"}, {"opacity": 1, "transform": "none"}],
    "wipe": [
        {"opacity": 0, "clipPath": "inset(0 100% 0 0)"},
        {"opacity": 1, "clipPath": "inset(0 0% 0 0)"},
    ],
}

_TRANSITION: dict[str, Keyframes] = {
    "fade": [{"opacity": 0}, {"opacity": 1}],
    "slide": [{"transform": "translateX(100%)"}, {"transform": "translateX(0%)"}],
    "wipe": [{"clipPath": "inset(0 100% 0 0)"}, {"clipPath": "inset(0 0% 0 0)"}],
    "zoom": [{"opacity": 0, "transform": "scale(0.8)"}, {"opacity": 1, "transform": "scale(1)"}],
}


def enter_keyframes(name: str) -> Keyframes:
    return [dict(frame) for frame in _ENTER[name]]


def transition_keyframes(name: str) -> Keyframes:
    return [dict(frame) for frame in _TRANSITION[name]]
