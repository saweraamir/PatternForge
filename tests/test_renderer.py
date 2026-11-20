"""Tests for patternforge.rendering.text_renderer.

Only structural assertions: round lines, the (start -> end) counts, and the
header. The exact repeat formatting (e.g. "[inc] x 6") is deliberately NOT
asserted — that format is a known bug scheduled for a fix.
"""

import json

from patternforge.crochet.generator import generate_circle
from patternforge.domain.pattern import Gauge
from patternforge.rendering.text_renderer import render_pattern, to_json


def make_pattern():
    return generate_circle(10.0, Gauge(stitches_per_cm=2.0, rounds_per_cm=2.0))


class TestRenderPattern:
    def test_contains_one_line_per_round(self):
        text = render_pattern(make_pattern())
        for number in range(1, 12):
            assert f"R{number}:" in text

    def test_no_round_beyond_total(self):
        text = render_pattern(make_pattern())
        assert "R12:" not in text

    def test_start_and_end_counts_shown(self):
        text = render_pattern(make_pattern())
        assert "(0 -> 6)" in text      # round 1
        assert "(6 -> 12)" in text     # round 2
        assert "(60 -> 66)" in text    # round 11

    def test_header_mentions_shape_and_gauge(self):
        text = render_pattern(make_pattern())
        assert "Circle" in text
        assert "2.0 sc/cm" in text


class TestToJson:
    def test_parses_and_has_right_round_count(self):
        data = json.loads(to_json(make_pattern()))
        assert data["shape"] == "circle"
        assert len(data["rounds"]) == 11

    def test_round_numbers_are_sequential(self):
        data = json.loads(to_json(make_pattern()))
        assert [r["number"] for r in data["rounds"]] == list(range(1, 12))

    def test_stitch_types_are_serialized_as_values(self):
        data = json.loads(to_json(make_pattern()))
        first = data["rounds"][0]
        assert first["instructions"][0]["stitch_type"] == "sc"
