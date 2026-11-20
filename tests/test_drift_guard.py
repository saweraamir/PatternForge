"""Drift guard: validator and geometry must agree on canonical circle growth."""

from patternforge.crochet.geometry import STITCHES_PER_INCREASE_ROUND
from patternforge.validation.pattern_validator import CIRCLE_GROWTH_PER_ROUND


def test_validator_and_geometry_agree_on_circle_growth():
    assert CIRCLE_GROWTH_PER_ROUND == STITCHES_PER_INCREASE_ROUND
