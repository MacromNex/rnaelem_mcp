"""BUG-Y: --config values must not be clobbered by CLI defaults."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_cli_overrides_drops_unset_values():
    sys.path.insert(0, str(ROOT / "scripts"))
    from lib.utils import cli_overrides
    assert cli_overrides(n_estimators=None, force=False, verbose=True) == {"verbose": True}
    assert cli_overrides(model_type="gradient_boost") == {"model_type": "gradient_boost"}


def test_config_force_overwrite_is_honoured(stub_tools, tmp_path):
    out = tmp_path / "out"
    (out / "exists").mkdir(parents=True)
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"force_overwrite": True}))
    r = subprocess.run([
        sys.executable, str(ROOT / "scripts" / "simple_pipeline.py"),
        "--input", str(ROOT / "examples" / "data" / "positive.fa"),
        "--pattern", str(ROOT / "examples" / "data" / "simple_pattern.txt"),
        "--output", str(out / "exists"), "--config", str(cfg),
    ], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
