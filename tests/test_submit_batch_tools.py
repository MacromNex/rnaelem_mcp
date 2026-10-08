"""BUG-E/F: batch submit tools must be supported by the underlying scripts."""
import time

import pytest

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POS = str(ROOT / "examples" / "data" / "positive.fa")


@pytest.fixture
def isolated_jobs(tmp_path, monkeypatch):
    from jobs.manager import job_manager
    jdir = tmp_path / "jobs"
    jdir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(job_manager, "jobs_dir", jdir, raising=False)
    return job_manager


def _wait(jm, jid, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        s = jm.get_job_status(jid)
        if s.get("status") in ("completed", "failed", "cancelled"):
            return s
        time.sleep(0.3)
    return jm.get_job_status(jid)


def test_submit_batch_motif_scanning_completes(stub_tools, isolated_jobs, tmp_path):
    from server import submit_batch_motif_scanning
    m = tmp_path / "m.model"
    m.write_text("stub model\n")
    r = submit_batch_motif_scanning([POS], str(m), output_dir=str(tmp_path / "bs"))
    assert _wait(isolated_jobs, r["job_id"])["status"] == "completed"


def test_submit_batch_ml_analysis_completes(stub_tools, isolated_jobs, tmp_path):
    from server import submit_batch_ml_analysis
    r = submit_batch_ml_analysis([POS], output_dir=str(tmp_path / "bml"))
    assert _wait(isolated_jobs, r["job_id"])["status"] == "completed"
