#!/usr/bin/env python3
"""Job management for long-running RNAelem tasks."""

import os
import sys
import uuid
import json
import subprocess
import threading
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from loguru import logger

class JobStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

def build_script_command(script_path: str, args: Dict[str, Any],
                         python_executable: str = None) -> list:
    """Build the argv for a background script job.

    ``args`` keys are the target script's exact long option names, without the
    leading ``--`` (for example ``"model-type"``). Booleans are emitted as bare
    store_true style flags, sequences expand after a single option, and ``None``
    values are skipped.
    """
    cmd = [python_executable or sys.executable, str(script_path)]
    for key, value in args.items():
        if value is None:
            continue
        option = f"--{key}"
        if isinstance(value, bool):
            if value:
                cmd.append(option)
        elif isinstance(value, (list, tuple)):
            cmd.append(option)
            cmd.extend(str(v) for v in value)
        else:
            cmd.extend([option, str(value)])
    return cmd


class JobManager:
    """Manages asynchronous job execution."""

    def __init__(self, jobs_dir: Path = None):
        self.jobs_dir = jobs_dir or Path(__file__).parent.parent.parent / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self._running_jobs: Dict[str, subprocess.Popen] = {}
        self._cancelled: set = set()

    def submit_job(
        self,
        script_path: str,
        args: Dict[str, Any],
        job_name: str = None
    ) -> Dict[str, Any]:
        """Submit a new job for background execution.

        Args:
            script_path: Path to the script to run
            args: Arguments to pass to the script
            job_name: Optional name for the job

        Returns:
            Dict with job_id and status
        """
        job_id = str(uuid.uuid4())[:8]
        job_dir = self.jobs_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=True)

        # Save job metadata
        metadata = {
            "job_id": job_id,
            "job_name": job_name or f"job_{job_id}",
            "script": script_path,
            "args": args,
            "status": JobStatus.PENDING.value,
            "submitted_at": datetime.now().isoformat(),
            "started_at": None,
            "completed_at": None,
            "error": None
        }

        self._save_metadata(job_id, metadata)

        # Start job in background
        self._start_job(job_id, script_path, args, job_dir)

        return {
            "status": "submitted",
            "job_id": job_id,
            "message": f"Job submitted. Use get_job_status('{job_id}') to check progress."
        }

    def _start_job(self, job_id: str, script_path: str, args: Dict, job_dir: Path):
        """Start job execution in background thread."""
        def run_job():
            metadata = self._load_metadata(job_id)
            metadata["status"] = JobStatus.RUNNING.value
            metadata["started_at"] = datetime.now().isoformat()
            self._save_metadata(job_id, metadata)

            try:
                # Build command
                cmd = build_script_command(script_path, args)

                # Set output paths for structured output
                output_file = job_dir / "output.json"
                if not ({"output_dir", "output", "outdir"} & set(args)):
                    cmd.extend(["--output", str(job_dir)])

                # Run script
                log_file = job_dir / "job.log"
                with open(log_file, 'w') as log:
                    process = subprocess.Popen(
                        cmd,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        cwd=str(Path(script_path).parent.parent)
                    )
                    self._running_jobs[job_id] = process
                    process.wait()

                # Update status
                if job_id in self._cancelled:
                    metadata["status"] = JobStatus.CANCELLED.value
                    metadata["error"] = None
                elif process.returncode == 0:
                    metadata["status"] = JobStatus.COMPLETED.value
                    # Try to collect results from script output
                    self._collect_job_results(job_id, job_dir, args)
                else:
                    metadata["status"] = JobStatus.FAILED.value
                    metadata["error"] = f"Process exited with code {process.returncode}"

            except Exception as e:
                metadata["status"] = JobStatus.FAILED.value
                metadata["error"] = str(e)
                logger.error(f"Job {job_id} failed: {e}")

            finally:
                # Never let a terminated process clobber a recorded cancellation.
                current = self._load_metadata(job_id)
                if (job_id in self._cancelled
                        or (current and current.get("status") == JobStatus.CANCELLED.value)):
                    metadata["status"] = JobStatus.CANCELLED.value
                    metadata["error"] = None
                metadata["completed_at"] = datetime.now().isoformat()
                self._save_metadata(job_id, metadata)
                self._running_jobs.pop(job_id, None)
                self._cancelled.discard(job_id)

        thread = threading.Thread(target=run_job, daemon=True)
        thread.start()

    def _collect_job_results(self, job_id: str, job_dir: Path, args: Dict):
        """Collect JSON results and produced files from a completed job.

        The submit tools pass their destination as ``output`` (a file or a
        directory), ``output_dir`` or ``outdir`` -- all three are inspected.
        Directories are walked recursively so batch jobs that write into
        per-dataset sub-directories are reported too. JSON payloads are keyed
        by their path relative to that directory, so same-named files in
        different sub-directories do not overwrite each other.
        """
        locations = [(name, job_dir / name)
                     for name in ("output.json", "result.json", "results.json")]
        produced_files = set()

        def add_tree(base: Path, limit: int = 500):
            seen = 0
            for item in base.rglob("*"):
                seen += 1
                if seen > limit:
                    break
                if not item.is_file():
                    continue
                rel = item.relative_to(base)
                produced_files.add(str(rel))
                if item.suffix == ".json":
                    locations.append((str(rel), item))

        for key in ("output_dir", "outdir", "output"):
            value = args.get(key)
            if not isinstance(value, str) or not value:
                continue
            path = Path(value)
            if path.suffix == ".json":
                locations.append((path.name, path))
                if path.exists():
                    produced_files.add(path.name)
            elif path.is_dir():
                add_tree(path)
            elif path.exists():
                produced_files.add(path.name)

        result_files = {}
        for name, output_file in locations:
            if not output_file.exists() or not output_file.is_file():
                continue
            try:
                with open(output_file) as f:
                    result_files[name] = json.load(f)
            except (json.JSONDecodeError, OSError):
                continue

        if produced_files:
            result_files["output_files"] = sorted(produced_files)

        if result_files:
            results_file = job_dir / "collected_results.json"
            tmp_file = results_file.with_name(
                f"{results_file.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
            with open(tmp_file, "w") as f:
                json.dump(result_files, f, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_file, results_file)

    def get_job_status(self, job_id: str) -> Dict[str, Any]:
        """Get status of a submitted job."""
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        result = {
            "job_id": job_id,
            "job_name": metadata.get("job_name"),
            "status": metadata["status"],
            "submitted_at": metadata.get("submitted_at"),
            "started_at": metadata.get("started_at"),
            "completed_at": metadata.get("completed_at")
        }

        if metadata["status"] == JobStatus.FAILED.value:
            result["error"] = metadata.get("error")

        return result

    def get_job_result(self, job_id: str) -> Dict[str, Any]:
        """Get results of a completed job."""
        metadata = self._load_metadata(job_id)
        if not metadata:
            return {"status": "error", "error": f"Job {job_id} not found"}

        if metadata["status"] != JobStatus.COMPLETED.value:
            return {
                "status": "error",
                "result_available": False,
                "error": f"Job not completed. Current status: {metadata['status']}"
            }

        # Load output - try multiple sources
        job_dir = self.jobs_dir / job_id

        # First try collected results (tolerate a truncated/partial file)
        collected_results = job_dir / "collected_results.json"
        if collected_results.exists():
            try:
                with open(collected_results) as f:
                    result = json.load(f)
                return {"status": "success", "result_available": True, "result": result}
            except (json.JSONDecodeError, OSError):
                pass

        # Fallback to checking common output files
        output_files = [
            job_dir / "output.json",
            job_dir / "result.json"
        ]

        for output_file in output_files:
            if output_file.exists():
                try:
                    with open(output_file) as f:
                        result = json.load(f)
                    return {"status": "success", "result_available": True, "result": result}
                except json.JSONDecodeError:
                    continue

        # If no structured output, return job directory contents. The
        # result_available flag lets callers distinguish "the job ran" from
        # "there is a real result payload" (R11).
        return {
            "status": "success",
            "result_available": False,
            "result": {
                "job_directory": str(job_dir),
                "output_files": [f.name for f in job_dir.iterdir() if f.is_file()]
            }
        }

    def get_job_log(self, job_id: str, tail: int = 50) -> Dict[str, Any]:
        """Get log output from a job (tail=0 returns every line)."""
        if tail is not None and tail < 0:
            return {"status": "error", "error": f"tail must be >= 0, got {tail}"}

        job_dir = self.jobs_dir / job_id
        log_file = job_dir / "job.log"

        if not log_file.exists():
            return {"status": "error", "error": f"Log not found for job {job_id}"}

        with open(log_file) as f:
            lines = f.readlines()

        return {
            "status": "success",
            "job_id": job_id,
            "log_lines": lines[-tail:] if tail else lines,
            "total_lines": len(lines)
        }

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        """Cancel a running job and pin the terminal status to 'cancelled'."""
        process = self._running_jobs.get(job_id)
        if process is None:
            return {"status": "error", "error": f"Job {job_id} not running"}

        self._cancelled.add(job_id)
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

        metadata = self._load_metadata(job_id) or {"job_id": job_id}
        metadata["status"] = JobStatus.CANCELLED.value
        metadata["error"] = None
        metadata["completed_at"] = datetime.now().isoformat()
        self._save_metadata(job_id, metadata)
        return {"status": "success", "message": f"Job {job_id} cancelled"}

    def list_jobs(self, status: Optional[str] = None) -> Dict[str, Any]:
        """List all jobs, optionally filtered by status."""
        jobs = []
        if not self.jobs_dir.exists():
            # The directory can be removed while the server is running.
            return {"status": "success", "jobs": jobs, "total": 0}
        for job_dir in self.jobs_dir.iterdir():
            if job_dir.is_dir():
                metadata = self._load_metadata(job_dir.name)
                if metadata:
                    if status is None or metadata["status"] == status:
                        jobs.append({
                            "job_id": metadata["job_id"],
                            "job_name": metadata.get("job_name"),
                            "status": metadata["status"],
                            "submitted_at": metadata.get("submitted_at")
                        })

        # Sort by submission time (newest first)
        jobs.sort(key=lambda x: x.get("submitted_at", ""), reverse=True)

        return {"status": "success", "jobs": jobs, "total": len(jobs)}

    def _save_metadata(self, job_id: str, metadata: Dict):
        """Save job metadata to disk atomically.

        Readers poll this file while the background thread updates it, so the
        write must never expose a truncated file.
        """
        meta_file = self.jobs_dir / job_id / "metadata.json"
        meta_file.parent.mkdir(parents=True, exist_ok=True)
        tmp_file = meta_file.with_name(
            f"{meta_file.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
        with open(tmp_file, 'w') as f:
            json.dump(metadata, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_file, meta_file)

    def _load_metadata(self, job_id: str) -> Optional[Dict]:
        """Load job metadata from disk, tolerating a concurrent writer."""
        meta_file = self.jobs_dir / job_id / "metadata.json"
        if not meta_file.exists():
            return None
        try:
            with open(meta_file) as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            # A reader may race a concurrent os.replace; retry once, then
            # report "not found" instead of crashing status polling.
            try:
                with open(meta_file) as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError):
                return None

# Global job manager instance
job_manager = JobManager()