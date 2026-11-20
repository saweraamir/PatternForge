"""Tests for patternforge.cli — argument handling and output formats."""

import json

import pytest

from patternforge.cli import main


class TestTextOutput:
    def test_valid_run_exits_zero(self, capsys):
        code = main(["--diameter", "10", "--gauge", "2.0"])
        assert code == 0
        out = capsys.readouterr().out
        assert "R1:" in out
        assert "R11:" in out

    def test_rounds_per_cm_default_is_accepted(self, capsys):
        assert main(["--diameter", "10", "--gauge", "2.0"]) == 0


class TestJsonOutput:
    def test_json_flag_produces_parseable_json(self, capsys):
        code = main(["--diameter", "10", "--gauge", "2.0", "--json"])
        assert code == 0
        data = json.loads(capsys.readouterr().out)
        assert data["shape"] == "circle"
        assert len(data["rounds"]) == 11

    def test_json_round_numbers_are_sequential(self, capsys):
        main(["--diameter", "10", "--gauge", "2.0", "--json"])
        data = json.loads(capsys.readouterr().out)
        assert [r["number"] for r in data["rounds"]] == list(range(1, 12))


class TestInvalidInput:
    @pytest.mark.parametrize(
        "args",
        [
            ["--diameter", "-1", "--gauge", "2.0"],
            ["--diameter", "0", "--gauge", "2.0"],
            ["--diameter", "10", "--gauge", "0"],
            ["--diameter", "10", "--gauge", "-2.0"],
        ],
    )
    def test_non_positive_inputs_exit_nonzero_with_stderr(self, args, capsys):
        code = main(args)
        captured = capsys.readouterr()
        assert code != 0
        assert captured.err.strip()
        assert "Error" in captured.err

    def test_missing_required_args_exit_nonzero(self, capsys):
        with pytest.raises(SystemExit) as excinfo:
            main([])
        assert excinfo.value.code != 0
