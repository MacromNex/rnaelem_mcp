"""BUG-D: ml_analysis.py must accept the CLI options README documents."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_ml_analysis_accepts_test_size_and_n_estimators():
    """README documents --test-size / --n-estimators for ml_analysis.py."""
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "ml_analysis.py"),
                        "--positive", "/tmp/__nope_pos__.fa",
                        "--test-size", "0.3", "--n-estimators", "10",
                        "--output", "/tmp/__nope_ml__"],
                       capture_output=True, text=True)
    # Only the *option parsing* contract is in scope here; exit-code
    # behaviour is covered by tests/test_cli_exit_codes.py (BUG-G).
    assert "unrecognized arguments" not in r.stderr, r.stderr
