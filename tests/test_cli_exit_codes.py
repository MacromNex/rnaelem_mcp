"""BUG-G: every CLI must exit non-zero when its run fails (R17)."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
POS = str(ROOT / "examples" / "data" / "positive.fa")


@pytest.mark.parametrize("script,args", [
    ("simple_pipeline.py", ["--input", POS, "--pattern", "/tmp/__nope_pat__.txt",
                            "--output", "/tmp/__nope_pipe__"]),
    ("motif_scanning.py", ["--input", POS, "--model", "/tmp/__nope_model__.model",
                           "--output", "/tmp/__nope_scan__.json"]),
    ("ml_analysis.py", ["--positive", "/tmp/__nope_pos__.fa", "--output", "/tmp/__nope_ml__"]),
])
def test_bad_input_exits_nonzero(script, args):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args],
                       capture_output=True, text=True)
    assert r.returncode != 0, f"{script} exited 0 on failure:\n{r.stdout}\n{r.stderr}"
