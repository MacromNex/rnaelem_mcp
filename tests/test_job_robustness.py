"""Job tooling must survive damaged/absent runtime state.

- get_job_result crashed on a truncated collected_results.json (the file is
  written by the worker, so a partial write is possible).
- list_jobs crashed with FileNotFoundError when the jobs directory had been
  removed while the server was running.
"""
import json
import shutil
from pathlib import Path

from jobs.manager import JobManager

META = {"job_id": "job1", "job_name": "x", "status": "completed",
        "submitted_at": "t", "started_at": "t", "completed_at": "t", "error": None}


def _completed_job(jm, jid="job1"):
    d = jm.jobs_dir / jid
    d.mkdir(parents=True, exist_ok=True)
    (d / "metadata.json").write_text(json.dumps(META | {"job_id": jid}))
    return d


def test_get_job_result_tolerates_corrupt_collected_results(tmp_path):
    jm = JobManager(jobs_dir=tmp_path / "jobs")
    d = _completed_job(jm)
    (d / "collected_results.json").write_text('{"broken": ')
    r = jm.get_job_result("job1")            # must not raise
    assert r["status"] == "success", r
    assert r["result_available"] is False, r


def test_list_jobs_with_missing_jobs_dir(tmp_path):
    jm = JobManager(jobs_dir=tmp_path / "jobs")
    shutil.rmtree(jm.jobs_dir)               # deleted while running
    r = jm.list_jobs()
    assert r == {"status": "success", "jobs": [], "total": 0}, r


def test_collect_job_results_writes_valid_json(tmp_path):
    jm = JobManager(jobs_dir=tmp_path / "jobs")
    d = _completed_job(jm)
    outdir = tmp_path / "out"
    outdir.mkdir()
    (outdir / "metrics.json").write_text('{"auc": 0.9}')
    jm._collect_job_results("job1", d, {"output_dir": str(outdir)})
    data = json.loads((d / "collected_results.json").read_text())
    assert data["metrics.json"]["auc"] == 0.9
