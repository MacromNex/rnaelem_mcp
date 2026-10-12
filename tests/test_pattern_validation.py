"""validate_input_files(file_type="pattern") must accept real pattern syntax.

It tested every character of the whole file against "().&", so any multi-line
pattern list -- and the "*" insertion marker used by RNAelem -- was reported
invalid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_accepts_multiline_pattern_list_with_insertion_marker(tmp_path):
    from server import validate_input_files
    p = tmp_path / "plist.txt"
    p.write_text(".....\n((...*))...\n.(.*.)...\n")
    r = validate_input_files(str(p), "pattern")
    assert r["status"] == "success"
    assert r["is_valid_pattern"] is True, r
    assert r["pattern_count"] == 3, r


def test_accepts_single_pattern():
    from server import validate_input_files
    r = validate_input_files(str(ROOT / "examples" / "data" / "simple_pattern.txt"), "pattern")
    assert r["is_valid_pattern"] is True, r


def test_rejects_nonsense_pattern(tmp_path):
    from server import validate_input_files
    bad = tmp_path / "bad.txt"
    bad.write_text("NOT-A-PATTERN\n")
    r = validate_input_files(str(bad), "pattern")
    assert r["is_valid_pattern"] is False, r
