"""The shipped examples/data/pattern_list must contain valid patterns.

Regression: one entry ended with a stray "}" (12 chars where every other
pattern is 11), which made RNAelem-style validation reject the whole file.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERN_LIST = ROOT / "examples" / "data" / "pattern_list"
ALLOWED = set("().*&")


def _patterns():
    return [l.strip() for l in PATTERN_LIST.read_text().splitlines() if l.strip()]


def test_every_pattern_uses_valid_characters():
    bad = [(i, p) for i, p in enumerate(_patterns(), 1) if set(p) - ALLOWED]
    assert not bad, bad


def test_file_is_accepted_by_validate_input_files():
    from server import validate_input_files
    r = validate_input_files(str(PATTERN_LIST), "pattern")
    assert r["is_valid_pattern"] is True, r
