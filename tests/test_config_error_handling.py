"""A bad --config must fail cleanly, like every other CLI error path.

The config file was opened before the try/except, so an unreadable path or
malformed JSON produced an unhandled traceback instead of the usual
"❌ Error: ..." message.
"""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BASE = {
    "simple_pipeline.py": ["--input", str(ROOT / "examples/data/positive.fa"),
                           "--pattern", str(ROOT / "examples/data/simple_pattern.txt")],
    "motif_scanning.py": ["--input", str(ROOT / "examples/data/positive.fa"),
                          "--model", "/tmp/__cfg_test__.model"],
    "ml_analysis.py": ["--positive", str(ROOT / "examples/data/positive.fa")],
}


@pytest.mark.parametrize("script", list(BASE))
@pytest.mark.parametrize("kind", ["missing", "badjson"])
def test_bad_config_fails_cleanly(script, kind, tmp_path):
    if kind == "missing":
        cfg = tmp_path / "nope.json"
    else:
        cfg = tmp_path / "bad.json"
        cfg.write_text("{ not json")
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *BASE[script],
                        "--output", str(out), "--config", str(cfg)],
                       capture_output=True, text=True)
    combined = r.stdout + r.stderr
    assert r.returncode != 0, combined
    assert "Traceback" not in combined, combined
    assert "❌ Error" in combined, combined
