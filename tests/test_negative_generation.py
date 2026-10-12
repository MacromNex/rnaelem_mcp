"""Auto-generated negatives must work for mixed-case / T-containing FASTA.

The real dishuffle.py only understands uppercase A/C/G/U, while the feature
extractor normalises case and folds T->U. A lowercase or T-containing input
therefore used to fail only in the negative-generation step. The stub used
here mimics dishuffle's case sensitivity so the check is meaningful offline.
"""
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

STRICT_DISHUFFLE = '''#!/usr/bin/env python3
import sys
from pathlib import Path
seqs, name, buf = [], None, []
for line in Path(sys.argv[1]).read_text().splitlines():
    if line.startswith(">"):
        if name is not None:
            seqs.append((name, "".join(buf)))
        name, buf = line[1:], []
    else:
        buf.append(line.strip())
if name is not None:
    seqs.append((name, "".join(buf)))
for nm, sq in seqs:
    for c in sq:
        if c not in "ACGU":
            sys.stderr.write(f"KeyError: {c!r}\\n")
            sys.exit(1)
    sys.stdout.write(f">{nm}_shuf\\n{sq[::-1]}\\n")
'''


@pytest.fixture
def strict_dishuffle(stub_tools):
    p = stub_tools / "dishuffle.py"
    p.write_text(STRICT_DISHUFFLE)
    p.chmod(p.stat().st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    return p


def _write(path, seqs):
    path.write_text("".join(f">s{i}\n{s}\n" for i, s in enumerate(seqs)))


@pytest.mark.parametrize("seq", ["gcgcgcgcgc", "GCGCTGCGCT", "AUAUAUAUAU"])
def test_auto_negative_generation_accepts_case_and_t(seq, strict_dishuffle, tmp_path):
    import ml_analysis
    pos = tmp_path / "pos.fa"
    _write(pos, [seq] * 10)
    res = ml_analysis.run_ml_analysis(pos, tmp_path / "out")
    assert res["metadata"]["n_positive"] == 10
    assert res["metadata"]["n_negative"] == 10


def test_use_case_5_auto_negatives_accept_lowercase(strict_dishuffle, tmp_path):
    pos = tmp_path / "pos.fa"
    _write(pos, ["gcgcgcgcgc"] * 10)
    r = subprocess.run([sys.executable, str(ROOT / "examples" / "use_case_5_ml_analysis.py"),
                        "--positive", str(pos), "--output", str(tmp_path / "uc5"),
                        "--model-type", "random_forest"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
