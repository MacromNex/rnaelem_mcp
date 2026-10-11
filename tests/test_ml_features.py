"""BUG-S: ML features/labels must carry real signal and both classes.

Root cause: ml_analysis fed a *single* file to kmer-psp.py (constant scores),
and use_case_5 fed both files but kmer-psp.py emits only the positive set, so
labels collapsed to a single class too.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def _write(path, seqs):
    path.write_text("".join(f">s{i}\n{s}\n" for i, s in enumerate(seqs)))


@pytest.fixture
def toy_data(tmp_path):
    pos = tmp_path / "pos.fa"
    neg = tmp_path / "neg.fa"
    _write(pos, ["GCGCGCGCGC"] * 20)
    _write(neg, ["AUAUAUAUAU"] * 20)
    return pos, neg


def test_build_dataset_shape_labels_and_signal(toy_data):
    import ml_analysis
    pos, neg = toy_data
    X, y, names = ml_analysis.build_dataset(pos, neg)
    assert X.shape[1] == len(names) == 84          # 4 + 16 + 64 kmers
    assert set(np.unique(y)) == {0, 1}
    assert int(np.sum(y)) == 20                    # labels come from the files
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=0, stratify=y)
    clf = RandomForestClassifier(n_estimators=50, random_state=0).fit(Xtr, ytr)
    auc = roc_auc_score(yte, clf.predict_proba(Xte)[:, 1])
    assert auc >= 0.9, f"features carry no signal (AUC={auc:.3f})"


def test_run_ml_analysis_has_real_signal(toy_data, tmp_path):
    import ml_analysis
    pos, neg = toy_data
    res = ml_analysis.run_ml_analysis(pos, tmp_path / "out", negative_file=neg)
    assert res["metrics"]["auc"] >= 0.9, res["metrics"]
    assert res["metadata"]["n_positive"] == 20
    assert res["metadata"]["n_negative"] == 20


def test_use_case_5_no_single_class_crash(toy_data, tmp_path):
    pos, neg = toy_data
    out = tmp_path / "uc5"
    r = subprocess.run([sys.executable, str(ROOT / "examples" / "use_case_5_ml_analysis.py"),
                        "--positive", str(pos), "--negative", str(neg),
                        "--output", str(out), "--model-type", "random_forest"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
