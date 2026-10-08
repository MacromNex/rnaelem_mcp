"""BUG-H: status polling must never see a truncated metadata.json."""
import json
import threading
import time

from jobs.manager import JobManager


def test_load_metadata_tolerates_corrupt_file(tmp_path):
    jm = JobManager(jobs_dir=tmp_path)
    d = tmp_path / "jobx"
    d.mkdir()
    (d / "metadata.json").write_text("{ not valid json")
    assert jm._load_metadata("jobx") is None


def test_save_metadata_is_atomic_under_concurrent_read(tmp_path):
    """A strict (non-retrying) reader must never observe a partial file.

    The payload is large enough that an in-place truncate+write is reliably
    caught; an atomic temp-file + os.replace never exposes a partial file.
    """
    jm = JobManager(jobs_dir=tmp_path)
    jid = "jobz"
    (tmp_path / jid).mkdir()
    payload = {"job_id": jid, "status": "running", "pad": "x" * 200_000}
    jm._save_metadata(jid, payload)
    meta = tmp_path / jid / "metadata.json"

    stop = threading.Event()
    errors = []

    def writer():
        while not stop.is_set():
            jm._save_metadata(jid, payload)

    def strict_reader():
        while not stop.is_set():
            try:
                with open(meta) as f:          # strict: no retry, no tolerance
                    json.load(f)
            except Exception as e:              # noqa: BLE001
                errors.append(repr(e))
                return

    ts = [threading.Thread(target=writer), threading.Thread(target=strict_reader)]
    for t in ts:
        t.start()
    time.sleep(2.0)
    stop.set()
    for t in ts:
        t.join()
    assert not errors, errors[:3]
