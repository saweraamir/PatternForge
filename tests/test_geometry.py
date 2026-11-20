"""Tests for patternforge.crochet.geometry — pure math for the flat circle."""

from __future__ import annotations

import math

import pytest

from patternforge.crochet.geometry import (
    STITCHES_PER_INCREASE_ROUND,
    round_diameter_cm,
    rounds_for_circle,
    stitches_for_circle_round,
)
from patternforge.domain.pattern import Gauge


def make_gauge(spc: float = 2.0) -> Gauge:
    return Gauge(stitches_per_cm=spc, rounds_per_cm=2.0)


class TestStitchesForCircleRound:
    def test_round_1_is_six_stitches(self):
        assert stitches_for_circle_round(1) == 6

    def test_growth_is_six_per_round(self):
        assert stitches_for_circle_round(5) == 30
        assert stitches_for_circle_round(11) == 66

    @pytest.mark.parametrize("n", [0, -1, -10])
    def test_rejects_round_below_one(self, n):
        with pytest.raises(ValueError):
            stitches_for_circle_round(n)


class TestRoundDiameterCm:
    def test_matches_formula(self):
        for n in (1, 4, 11):
            expected = STITCHES_PER_INCREASE_ROUND * n / (math.pi * 2.0)
            assert round_diameter_cm(n, make_gauge()) == pytest.approx(expected)

    def test_scales_inversely_with_gauge(self):
        d_loose = round_diameter_cm(5, make_gauge(1.0))
        d_tight = round_diameter_cm(5, make_gauge(4.0))
        assert d_loose == pytest.approx(4 * d_tight)

    @pytest.mark.parametrize("n", [0, -3])
    def test_rejects_round_below_one(self, n):
        with pytest.raises(ValueError):
            round_diameter_cm(n, make_gauge())


class TestRoundsForCircle:
    def test_typical_target_needs_ceil(self):
        # x = 10 * pi * 2 / 6 = 10.47... -> 11 rounds.
        assert rounds_for_circle(10.0, make_gauge()) == 11

    @pytest.mark.parametrize("n,spc", [(1, 2.0), (7, 3.0), (11, 2.0), (23, 1.5)])
    def test_fp_snap_round_trip(self, n, spc):
        """A diameter produced by round_diameter_cm must not gain a round."""
        gauge = make_gauge(spc)
        assert rounds_for_circle(round_diameter_cm(n, gauge), gauge) == n

    def test_snap_does_not_mask_real_boundaries(self):
        gauge = make_gauge()
        d5 = round_diameter_cm(5, gauge)
        assert rounds_for_circle(d5 + 1e-6, gauge) == 6
        assert rounds_for_circle(d5 - 1e-6, gauge) == 5

    def test_tiny_diameter_clamps_to_one_round(self):
        # d(1) = 6 / (pi * 2) ~= 0.955 cm at 2 sc/cm: anything smaller is
        # still the smallest crochetable circle, i.e. exactly 1 round.
        assert rounds_for_circle(0.1, make_gauge()) == 1
        assert rounds_for_circle(0.001, make_gauge(10.0)) == 1

    @pytest.mark.parametrize("diameter", [0.0, -1.0])
    def test_rejects_non_positive_diameter(self, diameter):
        with pytest.raises(ValueError):
            rounds_for_circle(diameter, make_gauge())
