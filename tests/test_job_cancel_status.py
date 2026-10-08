"""BUG-I: cancelling a running job must not be overwritten back to failed."""
import time

from jobs.manager import JobManager, JobStatus


def test_cancel_preserves_cancelled_status(tmp_path):
    jm = JobManager(jobs_dir=tmp_path)
    sleeper = tmp_path / "sleeper.py"
    sleeper.write_text("import time\ntime.sleep(30)\n")
    sub = jm.submit_job(str(sleeper), {}, job_name="sleeper")
    jid = sub["job_id"]
    for _ in range(40):
        if jm.get_job_status(jid)["status"] == JobStatus.RUNNING.value:
            break
        time.sleep(0.1)
    jm.cancel_job(jid)
    time.sleep(1.0)
    assert jm.get_job_status(jid)["status"] == JobStatus.CANCELLED.value
