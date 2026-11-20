"""Tests for patternforge.crochet.generator — circle pattern construction."""

from __future__ import annotations

import pytest

from patternforge.crochet.generator import generate_circle
from patternforge.crochet.geometry import rounds_for_circle
from patternforge.domain.pattern import Gauge, StitchInstruction
from patternforge.domain.stitches import StitchType
from patternforge.validation import validate_pattern


def make_gauge(spc: float = 2.0) -> Gauge:
    return Gauge(stitches_per_cm=spc, rounds_per_cm=2.0)


class TestRound1:
    def test_is_six_sc_in_magic_ring(self):
        pattern = generate_circle(10.0, make_gauge())
        first = pattern.rounds[0]
        assert first.number == 1
        assert first.is_start_ring is True
        assert first.instructions == [StitchInstruction(StitchType.SC, count=6)]
        assert first.expected_start_count == 0
        assert first.expected_end_count == 6


class TestGeneratedRounds:
    def test_round_count_matches_geometry(self):
        gauge = make_gauge()
        pattern = generate_circle(10.0, gauge)
        assert len(pattern.rounds) == rounds_for_circle(10.0, gauge) == 11

    def test_round_n_ends_with_six_n_stitches(self):
        pattern = generate_circle(10.0, make_gauge())
        for index, round_ in enumerate(pattern.rounds, start=1):
            assert round_.expected_end_count == 6 * index

    def test_round_2_has_no_plain_sc_between_increases(self):
        pattern = generate_circle(10.0, make_gauge())
        second = pattern.rounds[1]
        assert second.instructions == [StitchInstruction(StitchType.INC, count=1, repeat=6)]

    def test_round_3_has_one_sc_between_increases(self):
        pattern = generate_circle(10.0, make_gauge())
        third = pattern.rounds[2]
        # Canonical round 3: [inc, sc] x 6 -> 6 increases + 6 sc = 18 = 6*3.
        assert third.instructions == [
            StitchInstruction(StitchType.INC, count=1, repeat=6),
            StitchInstruction(StitchType.SC, count=1, repeat=6),
        ]
        assert third.expected_end_count == 18


class TestGeneratedPatternsAreValid:
    @pytest.mark.parametrize(
        "diameter,spc",
        [
            (0.5, 2.0),   # below d(1): clamps to 1 round
            (5.0, 1.5),
            (10.0, 2.0),
            (33.3, 3.3),
        ],
    )
    def test_validate_pattern_passes(self, diameter, spc):
        pattern = generate_circle(diameter, make_gauge(spc))
        assert validate_pattern(pattern) == []

    @pytest.mark.parametrize("diameter", [0.0, -1.0])
    def test_rejects_non_positive_diameter(self, diameter):
        with pytest.raises(ValueError):
            generate_circle(diameter, make_gauge())
