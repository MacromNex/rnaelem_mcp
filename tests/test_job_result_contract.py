"""Job result/log contract.

- get_job_log(tail<0) used to slice `lines[1:]` and silently return the wrong
  set of lines.
- get_job_result returned status=success with only a directory listing and no
  indication that no structured result existed (R11).
"""
import time
from pathlib import Path

import pytest

from jobs.manager import JobManager

POS_FASTA = str(Path(__file__).resolve().parent.parent / "examples" / "data" / "positive.fa")


@pytest.fixture
def isolated_jobs(tmp_path, monkeypatch):
    from jobs.manager import job_manager
    jdir = tmp_path / "jobs"
    jdir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(job_manager, "jobs_dir", jdir, raising=False)
    return job_manager

WRITER = """import argparse, json, os
p = argparse.ArgumentParser(); p.add_argument('--output'); a = p.parse_args()
os.makedirs(a.output, exist_ok=True)
json.dump({'answer': 42}, open(os.path.join(a.output, 'output.json'), 'w'))
print('wrote result')
"""
NOOUT = "import sys\nprint('line1')\nprint('line2')\n"


def _wait(jm, jid, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        s = jm.get_job_status(jid)
        if s.get("status") in ("completed", "failed", "cancelled"):
            return s
        time.sleep(0.2)
    return jm.get_job_status(jid)


def test_get_job_log_rejects_negative_tail(tmp_path):
    jm = JobManager(jobs_dir=tmp_path)
    s = tmp_path / "j.py"
    s.write_text(NOOUT)
    jid = jm.submit_job(str(s), {})["job_id"]
    _wait(jm, jid)
    r = jm.get_job_log(jid, tail=-1)
    assert r["status"] == "error", r
    assert "tail" in r["error"]


def test_get_job_result_flags_missing_structured_result(tmp_path):
    jm = JobManager(jobs_dir=tmp_path)
    s = tmp_path / "j.py"
    s.write_text(NOOUT)
    jid = jm.submit_job(str(s), {})["job_id"]
    _wait(jm, jid)
    r = jm.get_job_result(jid)
    assert r["status"] == "success", r
    assert r["result_available"] is False, r


def test_get_job_result_marks_real_result_available(tmp_path):
    jm = JobManager(jobs_dir=tmp_path)
    s = tmp_path / "w.py"
    s.write_text(WRITER)
    jid = jm.submit_job(str(s), {})["job_id"]
    _wait(jm, jid)
    r = jm.get_job_result(jid)
    assert r["status"] == "success", r
    assert r["result_available"] is True, r
    assert r["result"], r


def _submit_and_run(stub_tools, isolated_jobs, fn, timeout=90):
    r = fn()
    s = _wait(isolated_jobs, r["job_id"], timeout=timeout)
    assert s["status"] == "completed", s
    return r["job_id"]


def test_scanning_job_collects_real_results(stub_tools, isolated_jobs, tmp_path):
    from server import submit_motif_scanning
    model = tmp_path / "m.model"
    model.write_text("stub\n")
    outdir = tmp_path / "scanout"
    jid = _submit_and_run(stub_tools, isolated_jobs,
                          lambda: submit_motif_scanning(POS_FASTA, str(model), output_dir=str(outdir)))
    r = isolated_jobs.get_job_result(jid)
    assert r["status"] == "success", r
    assert r["result_available"] is True, r
    assert "scan_results.json" in r["result"], r["result"]


def test_ml_job_collects_real_results(stub_tools, isolated_jobs, tmp_path):
    from server import submit_ml_analysis
    outdir = tmp_path / "mlout"
    jid = _submit_and_run(stub_tools, isolated_jobs,
                          lambda: submit_ml_analysis(POS_FASTA, n_estimators=10, output_dir=str(outdir)))
    r = isolated_jobs.get_job_result(jid)
    assert r["status"] == "success", r
    assert r["result_available"] is True, r
    assert "metrics.json" in r["result"], r["result"]


def test_batch_ml_job_collects_nested_results(stub_tools, isolated_jobs, tmp_path):
    from server import submit_batch_ml_analysis
    pos1, pos2 = tmp_path / "a.fa", tmp_path / "b.fa"
    for f, pre in ((pos1, "a"), (pos2, "b")):
        f.write_text("".join(f">{pre}{i}\nGCGCGCGC\n" for i in range(5)))
    outdir = tmp_path / "batch"
    jid = _submit_and_run(stub_tools, isolated_jobs,
                          lambda: submit_batch_ml_analysis([str(pos1), str(pos2)],
                                                           output_dir=str(outdir)))
    r = isolated_jobs.get_job_result(jid)
    assert r["status"] == "success", r
    assert r["result_available"] is True, r
    keys = r["result"]
    assert "a/metrics.json" in keys and "b/metrics.json" in keys, sorted(keys)
