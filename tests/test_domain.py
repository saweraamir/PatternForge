"""Tests for patternforge.domain — dataclass invariants and stitch semantics."""

from __future__ import annotations

import pytest

from patternforge.domain.pattern import Gauge, PatternRound, StitchInstruction
from patternforge.domain.shapes import ShapeDimensions, ShapeType
from patternforge.domain.stitches import StitchType


class TestGauge:
    def test_valid_gauge_is_accepted(self):
        gauge = Gauge(stitches_per_cm=2.0, rounds_per_cm=2.0)
        assert gauge.stitches_per_cm == 2.0
        assert gauge.rounds_per_cm == 2.0
        assert gauge.hook_mm is None
        assert gauge.yarn is None

    @pytest.mark.parametrize("spc", [0.0, -1.0])
    def test_rejects_non_positive_stitches_per_cm(self, spc):
        with pytest.raises(ValueError):
            Gauge(stitches_per_cm=spc, rounds_per_cm=2.0)

    @pytest.mark.parametrize("rpc", [0.0, -0.5])
    def test_rejects_non_positive_rounds_per_cm(self, rpc):
        with pytest.raises(ValueError):
            Gauge(stitches_per_cm=2.0, rounds_per_cm=rpc)


class TestStitchInstruction:
    def test_rejects_count_below_one(self):
        with pytest.raises(ValueError):
            StitchInstruction(StitchType.SC, count=0)

    def test_rejects_repeat_below_one(self):
        with pytest.raises(ValueError):
            StitchInstruction(StitchType.SC, count=1, repeat=0)

    @pytest.mark.parametrize(
        "stitch,consumed,produced",
        [
            (StitchType.SC, 1, 1),
            (StitchType.INC, 1, 2),
            (StitchType.DEC, 2, 1),
        ],
    )
    def test_per_unit_semantics(self, stitch, consumed, produced):
        instruction = StitchInstruction(stitch, count=1, repeat=1)
        assert instruction.total_consumed == consumed
        assert instruction.total_produced == produced

    @pytest.mark.parametrize(
        "stitch,count,repeat,consumed,produced",
        [
            (StitchType.SC, 3, 4, 12, 12),
            (StitchType.INC, 1, 6, 6, 12),
            (StitchType.DEC, 1, 6, 12, 6),
        ],
    )
    def test_count_and_repeat_multiply(self, stitch, count, repeat, consumed, produced):
        instruction = StitchInstruction(stitch, count=count, repeat=repeat)
        assert instruction.total_consumed == consumed
        assert instruction.total_produced == produced


class TestPatternRound:
    def test_rejects_round_number_below_one(self):
        with pytest.raises(ValueError):
            PatternRound(number=0, is_start_ring=True)

    @pytest.mark.parametrize("start,end", [(-1, 0), (0, -1)])
    def test_rejects_negative_expected_counts(self, start, end):
        with pytest.raises(ValueError):
            PatternRound(
                number=1,
                is_start_ring=True,
                expected_start_count=start,
                expected_end_count=end,
            )

    def test_start_ring_consumes_zero_regardless_of_instructions(self):
        ring = PatternRound(
            number=1,
            is_start_ring=True,
            instructions=[StitchInstruction(StitchType.SC, count=6)],
        )
        assert ring.total_consumed == 0
        assert ring.total_produced == 6

    def test_totals_sum_over_instructions(self):
        round_ = PatternRound(
            number=2,
            is_start_ring=False,
            instructions=[
                StitchInstruction(StitchType.INC, count=1, repeat=6),
                StitchInstruction(StitchType.SC, count=2, repeat=6),
            ],
        )
        assert round_.total_consumed == 6 + 12
        assert round_.total_produced == 12 + 12


class TestShapeDimensions:
    def test_all_none_is_allowed(self):
        dims = ShapeDimensions()
        assert dims.diameter_cm is None
        assert dims.height_cm is None

    @pytest.mark.parametrize("diameter", [0.0, -2.0])
    def test_rejects_non_positive_diameter(self, diameter):
        with pytest.raises(ValueError):
            ShapeDimensions(diameter_cm=diameter)

    @pytest.mark.parametrize("height", [0.0, -2.0])
    def test_rejects_non_positive_height(self, height):
        with pytest.raises(ValueError):
            ShapeDimensions(height_cm=height)

    def test_missing_fields_per_shape(self):
        assert ShapeDimensions().missing_fields(ShapeType.CIRCLE) == ["diameter_cm"]
        assert ShapeDimensions(diameter_cm=5).missing_fields(ShapeType.CIRCLE) == []
        assert ShapeDimensions(diameter_cm=5).missing_fields(ShapeType.CYLINDER) == [
            "height_cm"
        ]
        assert ShapeDimensions(
            diameter_cm=5, height_cm=7
        ).missing_fields(ShapeType.CYLINDER) == []
