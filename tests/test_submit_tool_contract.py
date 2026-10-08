"""BUG-A/C/D: submit_* tools must send options the scripts accept."""
import time

import pytest

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POS = str(ROOT / "examples" / "data" / "positive.fa")
PAT = str(ROOT / "examples" / "data" / "simple_pattern.txt")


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


def _model(tmp_path):
    m = tmp_path / "m.model"
    m.write_text("stub model\n")
    return str(m)


def test_submit_motif_discovery_completes(stub_tools, isolated_jobs, tmp_path):
    from server import submit_motif_discovery
    r = submit_motif_discovery(POS, PAT, output_dir=str(tmp_path / "disc"))
    assert r["status"] == "submitted"
    assert _wait(isolated_jobs, r["job_id"])["status"] == "completed"


def test_submit_motif_scanning_completes(stub_tools, isolated_jobs, tmp_path):
    from server import submit_motif_scanning
    outdir = tmp_path / "scan"
    r = submit_motif_scanning(POS, _model(tmp_path), output_dir=str(outdir))
    assert _wait(isolated_jobs, r["job_id"])["status"] == "completed"
    # output_dir is a directory; the script's --output is a file path
    assert (outdir / "scan_results.json").is_file()


def test_submit_ml_analysis_completes(stub_tools, isolated_jobs, tmp_path):
    from server import submit_ml_analysis
    r = submit_ml_analysis(POS, n_estimators=20, output_dir=str(tmp_path / "ml"))
    assert _wait(isolated_jobs, r["job_id"])["status"] == "completed"
