"""validate_input_files must not report success for invalid content.

The tool returned status=success and only set has_sequences / is_valid_pattern
to False, so a caller checking the machine-readable status would accept a
non-FASTA file, an empty file, or nonsense pattern text.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _v(p, t):
    from server import validate_input_files
    return validate_input_files(str(p), t)


def test_valid_fasta_is_success():
    r = _v(ROOT / "examples" / "data" / "positive.fa", "fasta")
    assert r["status"] == "success" and r["has_sequences"] is True, r


def test_non_fasta_content_is_error(tmp_path):
    p = tmp_path / "not.fa"; p.write_text("this is not fasta\n")
    r = _v(p, "fasta")
    assert r["status"] == "error", r
    assert r["has_sequences"] is False


def test_empty_fasta_is_error(tmp_path):
    p = tmp_path / "empty.fa"; p.write_text("")
    r = _v(p, "fasta")
    assert r["status"] == "error", r


def test_valid_pattern_list_is_success():
    r = _v(ROOT / "examples" / "data" / "pattern_list", "pattern")
    assert r["status"] == "success" and r["is_valid_pattern"] is True, r


def test_bad_pattern_is_error(tmp_path):
    p = tmp_path / "bad.txt"; p.write_text("XYZ\n")
    r = _v(p, "pattern")
    assert r["status"] == "error", r
    assert r["is_valid_pattern"] is False


def test_wrong_suffix_model_is_error(tmp_path):
    p = tmp_path / "x.txt"; p.write_text("stub\n")
    r = _v(p, "model")
    assert r["status"] == "error", r


def test_model_file_is_success(tmp_path):
    p = tmp_path / "x.model"; p.write_text("stub\n")
    r = _v(p, "model")
    assert r["status"] == "success", r
