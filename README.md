# PatternForge

PatternForge generates **structured, validated crochet patterns** from simple
measurements. Give it a target diameter and your gauge, and it produces a
round-by-round stitch plan using deterministic geometry rules (the canonical
6-increases-per-round flat circle) — no AI stitch identification from images.

The MVP supports the **flat circle** shape. Internally the code is layered so
that `cli → crochet/generator + rendering → domain`, with all modules
communicating through the domain dataclasses.

## Install

From the repository root:

```bash
pip install -e ".[dev]"
```

This installs the `patternforge` package in editable mode, plus the `dev`
extras (pytest).

## Usage

```bash
patternforge --diameter 10 --gauge 2.0
```

- `--diameter`: target diameter in centimeters (required)
- `--gauge`: single-crochet stitches per centimeter (required)
- `--rounds-per-cm`: rounds per centimeter (default: 2.0)
- `--json`: emit machine-readable JSON instead of text

You can also run it as a module without installing:

```bash
python -m patternforge.cli --diameter 10 --gauge 2.0
```

## Tests

The test suite is currently being rebuilt. Once tests are in place, run them
with [pytest](https://docs.pytest.org/):

```bash
pip install -e ".[dev]"
pytest
```
