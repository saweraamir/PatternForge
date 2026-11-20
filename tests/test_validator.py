"""Tests for patternforge.validation — rules V1 through V7, one exact trigger each."""

from __future__ import annotations

import copy

import pytest

from patternforge.crochet.generator import generate_circle
from patternforge.domain.pattern import Gauge, Pattern, PatternRound, StitchInstruction
from patternforge.domain.shapes import ShapeDimensions, ShapeType
from patternforge.domain.stitches import StitchType
from patternforge.validation import ValidationError, validate_pattern
from patternforge.validation.pattern_validator import SUPPORTED_CONVENTION


def make_gauge(spc: float = 2.0) -> Gauge:
    return Gauge(stitches_per_cm=spc, rounds_per_cm=2.0)


def base_rounds() -> list[PatternRound]:
    """A minimal, valid circle: magic ring + one increase round."""
    return [
        PatternRound(
            number=1,
            is_start_ring=True,
            instructions=[StitchInstruction(StitchType.SC, count=6)],
            expected_start_count=0,
            expected_end_count=6,
        ),
        PatternRound(
            number=2,
            is_start_ring=False,
            instructions=[StitchInstruction(StitchType.INC, count=1, repeat=6)],
            expected_start_count=6,
            expected_end_count=12,
        ),
    ]


def base_pattern(**overrides) -> Pattern:
    kwargs = dict(
        shape=ShapeType.CIRCLE,
        gauge=make_gauge(),
        dimensions=ShapeDimensions(diameter_cm=10.0),
        rounds=base_rounds(),
        convention="US",
    )
    kwargs.update(overrides)
    return Pattern(**kwargs)


def rule_ids(pattern: Pattern) -> list[str]:
    return [error.rule for error in validate_pattern(pattern)]


def only_rule(pattern: Pattern, rule: str) -> list[ValidationError]:
    """Assert the pattern triggers exactly `rule` and nothing else."""
    errors = validate_pattern(pattern)
    assert errors, f"expected {rule} errors, pattern validated cleanly"
    assert {e.rule for e in errors} == {rule}, [e.rule for e in errors]
    return errors


class TestV1Structure:
    def test_non_sequential_round_number(self):
        pattern = base_pattern()
        pattern.rounds[1].number = 3  # position 2 must be round 2
        errors = only_rule(pattern, "V1")
        assert errors[0].round_number == 3

    def test_empty_instructions(self):
        # Both rounds carry no instructions. V6 only applies to circles, so
        # a cylinder avoids co-firing it; V3 stays clean because 0 == 0.
        rounds = [
            PatternRound(number=1, is_start_ring=True, instructions=[]),
            PatternRound(number=2, is_start_ring=False, instructions=[]),
        ]
        pattern = base_pattern(
            shape=ShapeType.CYLINDER,
            dimensions=ShapeDimensions(diameter_cm=5.0, height_cm=8.0),
            rounds=rounds,
        )
        errors = only_rule(pattern, "V1")
        assert {e.round_number for e in errors} == {1, 2}

    def test_no_rounds_reports_v1(self):
        # An empty pattern also trips V2 (no start ring), but V1 must fire.
        rules = rule_ids(base_pattern(rounds=[]))
        assert "V1" in rules


class TestV2StartRing:
    def test_increase_in_start_ring(self):
        # 3 increases still produce 6 stitches, so V4/V6 stay clean.
        pattern = base_pattern()
        pattern.rounds[0].instructions = [
            StitchInstruction(StitchType.INC, count=1, repeat=3)
        ]
        errors = only_rule(pattern, "V2")
        assert "inc" in errors[0].message

    def test_start_ring_not_round_1(self):
        rounds = [
            PatternRound(
                number=1,
                is_start_ring=False,
                instructions=[StitchInstruction(StitchType.SC, count=6)],
                expected_start_count=0,
                expected_end_count=6,
            ),
            PatternRound(
                number=2,
                is_start_ring=True,
                instructions=[StitchInstruction(StitchType.SC, count=6)],
                expected_start_count=0,
                expected_end_count=6,
            ),
        ]
        # CYLINDER: a start ring in position 2 producing 6 would trip V6
        # on a circle; V6 only applies to circles.
        pattern = base_pattern(
            shape=ShapeType.CYLINDER,
            dimensions=ShapeDimensions(diameter_cm=5.0, height_cm=8.0),
            rounds=rounds,
        )
        errors = only_rule(pattern, "V2")
        assert errors[0].round_number == 2

    def test_two_start_rings(self):
        rounds = base_rounds()
        rounds[1].is_start_ring = True
        rounds[1].instructions = [StitchInstruction(StitchType.SC, count=6)]
        rounds[1].expected_start_count = 0
        rounds[1].expected_end_count = 6
        pattern = base_pattern(
            shape=ShapeType.CYLINDER,
            dimensions=ShapeDimensions(diameter_cm=5.0, height_cm=8.0),
            rounds=rounds,
        )
        only_rule(pattern, "V2")

    def test_no_start_ring(self):
        rounds = [
            PatternRound(
                number=1,
                is_start_ring=False,
                instructions=[StitchInstruction(StitchType.SC, count=6)],
                expected_start_count=0,
                expected_end_count=6,
            ),
            PatternRound(
                number=2,
                is_start_ring=False,
                instructions=[StitchInstruction(StitchType.INC, count=1, repeat=6)],
                expected_start_count=6,
                expected_end_count=12,
            ),
        ]
        pattern = base_pattern(
            shape=ShapeType.CYLINDER,
            dimensions=ShapeDimensions(diameter_cm=5.0, height_cm=8.0),
            rounds=rounds,
        )
        only_rule(pattern, "V2")
class TestV3Continuity:
    def test_consumption_mismatch(self):
        # [inc x5, sc x2]: produces 12 (V6-clean) but consumes 7 != 6.
        pattern = base_pattern()
        pattern.rounds[1].instructions = [
            StitchInstruction(StitchType.INC, count=1, repeat=5),
            StitchInstruction(StitchType.SC, count=1, repeat=2),
        ]
        errors = only_rule(pattern, "V3")
        assert errors[0].round_number == 2


class TestV4Claims:
    def test_wrong_start_claim(self):
        pattern = base_pattern()
        pattern.rounds[1].expected_start_count = 7  # recomputation gives 6
        errors = only_rule(pattern, "V4")
        assert errors[0].round_number == 2

    def test_wrong_end_claim(self):
        pattern = base_pattern()
        pattern.rounds[1].expected_end_count = 13  # instructions produce 12
        errors = only_rule(pattern, "V4")
        assert errors[0].round_number == 2

    def test_start_ring_claim_must_be_zero(self):
        pattern = base_pattern()
        pattern.rounds[0].expected_start_count = 1
        errors = only_rule(pattern, "V4")
        assert errors[0].round_number == 1


class TestV5Dimensions:
    def test_circle_missing_diameter(self):
        pattern = base_pattern(dimensions=ShapeDimensions())
        errors = only_rule(pattern, "V5")
        assert "diameter_cm" in errors[0].message

    def test_cylinder_missing_height(self):
        pattern = base_pattern(
            shape=ShapeType.CYLINDER,
            dimensions=ShapeDimensions(diameter_cm=5.0),
        )
        errors = only_rule(pattern, "V5")
        assert "height_cm" in errors[0].message

class TestV6CircleGrowth:
    def test_wrong_production_and_no_increase(self):
        # [sc x6]: consumes 6 (V3-clean) but produces 6 instead of 12;
        # it also lacks an increase, so two V6 errors fire.
        pattern = base_pattern()
        pattern.rounds[1].instructions = [StitchInstruction(StitchType.SC, count=6)]
        pattern.rounds[1].expected_end_count = 6
        errors = only_rule(pattern, "V6")
        assert len(errors) == 2

    def test_missing_increase_in_later_round(self):
        pattern = base_pattern()
        # Append a third round of plain sc: consumes 12 == round 2's
        # production. Position 3 canonically expects 6*3 = 18 stitches, and
        # no-increase rounds can never exceed the consumed count (only INC
        # produces more than it consumes), so production 12 trips BOTH V6
        # sub-checks — two errors, both rule V6, both on round 3.
        pattern.rounds.append(
            PatternRound(
                number=3,
                is_start_ring=False,
                instructions=[StitchInstruction(StitchType.SC, count=12)],
                expected_start_count=12,
                expected_end_count=12,
            )
        )
        errors = only_rule(pattern, "V6")
        assert len(errors) == 2
        assert {e.round_number for e in errors} == {3}
        assert any("no increase" in e.message for e in errors)


class TestV7Convention:
    def test_unsupported_convention(self):
        assert SUPPORTED_CONVENTION == "US"
        pattern = base_pattern(convention="UK")
        errors = only_rule(pattern, "V7")
        assert "UK" in errors[0].message


class TestErrorOrdering:
    def test_errors_are_reported_in_v1_to_v7_order(self):
        pattern = Pattern(
            shape=ShapeType.CIRCLE,
            gauge=make_gauge(),
            dimensions=ShapeDimensions(),  # V5: missing diameter
            convention="UK",               # V7: unsupported convention
            rounds=[
                # V1: number 5 at position 1; V2: start ring not round 1
                # and INC in the ring; V4: start claim != 0; V6: produces 4.
                PatternRound(
                    number=5,
                    is_start_ring=True,
                    instructions=[StitchInstruction(StitchType.INC, count=1, repeat=2)],
                    expected_start_count=1,
                    expected_end_count=4,
                ),
                # V3: consumes 6 but the round above produces 4; V6:
                # produces 6 at position 2 (expects 12) and has no increase.
                PatternRound(
                    number=9,
                    is_start_ring=False,
                    instructions=[StitchInstruction(StitchType.SC, count=6)],
                    expected_start_count=4,
                    expected_end_count=6,
                ),
            ],
        )
        rules = rule_ids(pattern)
        # Every rule fires at least once...
        assert set(rules) == {f"V{i}" for i in range(1, 8)}
        # ...and the sequence never goes backwards.
        order = {f"V{i}": i for i in range(1, 8)}
        positions = [order[rule] for rule in rules]
        assert positions == sorted(positions)


class TestPurity:
    def test_invalid_input_is_not_mutated(self):
        pattern = generate_circle(10.0, make_gauge())
        pattern.rounds[1].expected_start_count = 99  # a claim error
        snapshot = copy.deepcopy(pattern)
        validate_pattern(pattern)
        assert pattern == snapshot

    def test_valid_input_is_not_mutated(self):
        pattern = base_pattern()
        snapshot = copy.deepcopy(pattern)
        assert validate_pattern(pattern) == []
        assert pattern == snapshot

    @pytest.mark.parametrize(
        "diameter,spc",
        [(0.5, 2.0), (5.0, 1.5), (10.0, 2.0), (33.3, 3.3)],
    )
    def test_validate_never_raises_on_generated_patterns(self, diameter, spc):
        result = validate_pattern(generate_circle(diameter, make_gauge(spc)))
        assert isinstance(result, list)

    @pytest.mark.parametrize(
        "rounds",
        [
            [],
            [PatternRound(number=1, is_start_ring=True)],
            [
                PatternRound(
                    number=1,
                    is_start_ring=True,
                    instructions=[StitchInstruction(StitchType.DEC, count=3)],
                    expected_start_count=0,
                    expected_end_count=3,
                )
            ],
        ],
    )
    def test_validate_never_raises_on_degenerate_patterns(self, rounds):
        pattern = base_pattern(rounds=rounds)
        result = validate_pattern(pattern)
        assert isinstance(result, list)


