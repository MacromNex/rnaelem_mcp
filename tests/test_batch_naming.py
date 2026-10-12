"""Batch modes must not silently overwrite outputs for same-named inputs.

`--input x/same.fa y/same.fa --outdir out` used to write out/same.json twice;
`--positive x/same.fa y/same.fa --output out` used out/same/ twice.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL = None


def _write(path, seqs):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f">s{i}\n{s}\n" for i, s in enumerate(seqs)))


def _run(args):
    return subprocess.run([sys.executable, *args], capture_output=True, text=True)


def test_batch_scanning_same_basename_keeps_both(stub_tools, tmp_path):
    a, b = tmp_path / "x" / "same.fa", tmp_path / "y" / "same.fa"
    _write(a, ["GCGCGCGC"] * 4)
    _write(b, ["AUAUAUAU"] * 4)
    model = tmp_path / "m.model"
    model.write_text("stub\n")            # stub elem accepts any model file
    out = tmp_path / "out"
    r = _run([str(ROOT / "scripts" / "motif_scanning.py"),
              "--input", str(a), str(b), "--model", str(model), "--outdir", str(out)])
    assert r.returncode == 0, r.stdout + r.stderr
    files = sorted(p.name for p in out.glob("*.json"))
    assert len(files) == 2, files


def test_batch_ml_same_basename_keeps_both(stub_tools, tmp_path):
    a, b = tmp_path / "x" / "same.fa", tmp_path / "y" / "same.fa"
    _write(a, ["GCGCGCGCGC"] * 12)
    _write(b, ["AUAUAUAUAU"] * 12)
    out = tmp_path / "mlout"
    r = _run([str(ROOT / "scripts" / "ml_analysis.py"),
              "--positive", str(a), str(b), "--output", str(out)])
    assert r.returncode == 0, r.stdout + r.stderr
    dirs = sorted(p.name for p in out.iterdir() if p.is_dir())
    assert len(dirs) == 2, dirs
