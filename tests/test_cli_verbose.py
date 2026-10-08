"""BUG-K: --verbose must actually enable run_command tracing."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_verbose_emits_command(stub_tools, tmp_path):
    fasta = tmp_path / "in.fa"
    fasta.write_text(">a\nACGUACGUACGU\n")
    model = tmp_path / "m.model"
    model.write_text("stub\n")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "motif_scanning.py"),
                        "--input", str(fasta), "--model", str(model),
                        "--output", str(tmp_path / "out.json"), "--verbose"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "Running:" in r.stdout, r.stdout
