# queuectl/worker.py
import multiprocessing
import time
import signal
import subprocess
from datetime import datetime, timezone, timedelta
from queuectl.storage import fetch_one_pending_and_lock, update_job_state, get_config
from queuectl.models import Job, now_iso

_stop_event = multiprocessing.Event()

def backoff_delay(base, attempts):
    # attempts is number of times already attempted, so for next delay use base ** attempts
    try:
        b = int(base)
    except:
        b = 2
    return b ** attempts

def execute_job(job: Job):
    # run the job.command via subprocess
    try:
        completed = subprocess.run(job.command, shell=True)
        return completed.returncode, None
    except Exception as e:
        return 1, str(e)

def worker_loop(worker_id, poll_interval=1.0, backoff_base=2):
    print(f"[worker-{worker_id}] started")
    while not _stop_event.is_set():
        now = now_iso()
        job = fetch_one_pending_and_lock(lambda: now, now_iso_str=now)
        if job is None:
            time.sleep(poll_interval)
            continue
        print(f"[worker-{worker_id}] picked job {job.id} cmd={job.command} attempts={job.attempts}")
        code, err = execute_job(job)
        if code == 0:
            update_job_state(job.id, "completed", attempts=job.attempts + 1, last_error=None, run_after=None)
            print(f"[worker-{worker_id}] job {job.id} completed")
        else:
            next_attempts = job.attempts + 1
            if next_attempts > job.max_retries:
                # move to dead
                update_job_state(job.id, "dead", attempts=next_attempts, last_error=(err or f"exit:{code}"), run_after=None)
                print(f"[worker-{worker_id}] job {job.id} moved to DLQ")
            else:
                delay = backoff_delay(backoff_base, next_attempts)
                run_after = (datetime.now(timezone.utc) + timedelta(seconds=delay)).isoformat()
                update_job_state(job.id, "failed", attempts=next_attempts, last_error=(err or f"exit:{code}"), run_after=run_after)
                print(f"[worker-{worker_id}] job {job.id} scheduled retry in {delay}s (attempt {next_attempts})")
    print(f"[worker-{worker_id}] stopping")

def start_workers(count, backoff_base=2):
    procs = []
    _stop_event.clear()
    for i in range(count):
        p = multiprocessing.Process(target=worker_loop, args=(i+1, 1.0, backoff_base), daemon=True)
        p.start()
        procs.append(p)
    return procs

def stop_workers(procs):
    print("Stopping workers gracefully...")
    _stop_event.set()
    for p in procs:
        p.join(timeout=10)
        if p.is_alive():
            p.terminate()
