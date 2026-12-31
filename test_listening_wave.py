"""Tests for the top-edge listening indicator's deterministic wave geometry."""

import math

import pytest

from listening_wave import wave_heights


def test_wave_has_requested_number_of_bounded_bars():
    heights = wave_heights(0.75, 9)
    assert len(heights) == 9
    assert all(6 <= height <= 24 for height in heights)


def test_wave_is_deterministic_for_same_phase():
    assert wave_heights(2.5) == wave_heights(2.5)


@pytest.mark.parametrize("phase", [math.nan, math.inf, -math.inf])
def test_wave_rejects_non_finite_phase(phase):
    with pytest.raises(ValueError, match="phase must be finite"):
        wave_heights(phase)


@pytest.mark.parametrize("count", [0, -1, True, 2.5])
def test_wave_rejects_invalid_bar_count(count):
    with pytest.raises(ValueError, match="bar_count"):
        wave_heights(0.0, count)
