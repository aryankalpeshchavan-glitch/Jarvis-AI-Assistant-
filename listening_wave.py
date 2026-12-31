"""Deterministic wave geometry shared by the desktop listening indicator and tests."""

from __future__ import annotations

import math


def wave_heights(phase: float, bar_count: int = 9) -> tuple[int, ...]:
    """Return bounded bar heights for a calm, repeating voice-activity animation.

    The values are presentation-only; they do not inspect microphone samples.
    """
    if not math.isfinite(phase):
        raise ValueError("phase must be finite")
    if isinstance(bar_count, bool) or not isinstance(bar_count, int) or bar_count < 1:
        raise ValueError("bar_count must be a positive integer")
    return tuple(
        round(6 + 18 * abs(math.sin(phase + index * 0.55)))
        for index in range(bar_count)
    )
