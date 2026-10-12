"""Input validation must not silently accept unsupported values.

- analyze_sequences_ml / run_ml_analysis: unknown `model_type` used to fall
  back to RandomForest and still report success.
- validate_input_files: unknown `file_type` returned success with no checks.
- motif scanning: `threshold` outside the documented 0.0-1.0 was accepted.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
POS = str(ROOT / "examples" / "data" / "positive.fa")


def test_run_ml_analysis_rejects_unknown_model_type(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    import ml_analysis
    with pytest.raises(ValueError) as ei:
        ml_analysis.run_ml_analysis(POS, tmp_path / "o", model_type="nope")
    assert "model_type" in str(ei.value)


def test_analyze_sequences_ml_reports_error_for_unknown_model_type(stub_tools, tmp_path):
    from server import analyze_sequences_ml
    r = analyze_sequences_ml(POS, model_type="nope", output_dir=str(tmp_path / "o"))
    assert r["status"] == "error", r
    assert "model_type" in r["error"]


def test_analyze_sequences_ml_still_accepts_valid_types(stub_tools, tmp_path):
    from server import analyze_sequences_ml
    for mt in ("random_forest", "gradient_boost"):
        r = analyze_sequences_ml(POS, model_type=mt, n_estimators=10,
                                 output_dir=str(tmp_path / f"o_{mt}"))
        assert r["status"] == "success", (mt, r)


def test_validate_input_files_rejects_unknown_file_type():
    from server import validate_input_files
    r = validate_input_files(POS, "bogus")
    assert r["status"] == "error", r
    assert "file_type" in r["error"]


def test_run_motif_scanning_rejects_out_of_range_threshold(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    import motif_scanning
    with pytest.raises(ValueError) as ei:
        motif_scanning.run_motif_scanning(POS, "/tmp/__x__.model", threshold=1.5)
    assert "threshold" in str(ei.value)


def test_scan_motifs_reports_error_for_out_of_range_threshold(stub_tools, tmp_path):
    from server import scan_motifs
    model = tmp_path / "m.model"
    model.write_text("stub\n")
    r = scan_motifs(POS, str(model), threshold=-0.5)
    assert r["status"] == "error", r
    assert "threshold" in r["error"]
