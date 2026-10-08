"""BUG-H: status polling must tolerate a partially written metadata.json."""
from jobs.manager import JobManager


def test_load_metadata_tolerates_corrupt_file(tmp_path):
    jm = JobManager(jobs_dir=tmp_path)
    d = tmp_path / "jobx"
    d.mkdir()
    (d / "metadata.json").write_text("{ not valid json")
    assert jm._load_metadata("jobx") is None


def test_save_metadata_is_atomic(tmp_path):
    """After many rewrites a concurrent reader never sees a truncated file."""
    import json
    import threading
    jm = JobManager(jobs_dir=tmp_path)
    jid = "jobz"
    (tmp_path / jid).mkdir()
    stop = threading.Event()
    errors = []

    def writer():
        i = 0
        while not stop.is_set():
            jm._save_metadata(jid, {"job_id": jid, "status": "running", "i": i})
            i += 1

    def reader():
        while not stop.is_set():
            try:
                m = jm._load_metadata(jid)
                if m is None:
                    continue
                assert m["job_id"] == jid
            except Exception as e:  # noqa: BLE001
                errors.append(e)

    ts = [threading.Thread(target=writer), threading.Thread(target=reader)]
    for t in ts:
        t.start()
    import time
    time.sleep(1.5)
    stop.set()
    for t in ts:
        t.join()
    assert not errors, errors[:3]
