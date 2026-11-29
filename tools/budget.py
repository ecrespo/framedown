"""Fast-suite time budget (constitution Art. 5, REQ-PERF-004)."""

FAST_BUDGET_SECONDS = 60.0
_HEAVY_MARKERS = ("slow", "e2e", "engines")


def is_fast_selection(markexpr: str) -> bool:
    """True when the marker expression excludes every heavy marker (the default fast run)."""
    expr = " ".join(markexpr.split())
    return all(f"not {marker}" in expr for marker in _HEAVY_MARKERS)


def budget_exceeded(elapsed: float, markexpr: str, budget: float = FAST_BUDGET_SECONDS) -> bool:
    return is_fast_selection(markexpr) and elapsed > budget
