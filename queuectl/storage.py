# queuectl/storage.py
import sqlite3
import threading
from datetime import datetime, timezone
from queuectl.models import Job, now_iso

DB_PATH = "queuectl.db"
_lock = threading.Lock()

def get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=30, isolation_level=None)  # autocommit off when using BEGIN
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with _lock:
        conn = get_conn()
        cur = conn.cursor()
        cur.executescript("""
        BEGIN;
        CREATE TABLE IF NOT EXISTS jobs (
          id TEXT PRIMARY KEY,
          command TEXT NOT NULL,
          state TEXT NOT NULL,
          attempts INTEGER NOT NULL,
          max_retries INTEGER NOT NULL,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL,
          last_error TEXT,
          run_after TEXT
        );
        CREATE TABLE IF NOT EXISTS config (
          key TEXT PRIMARY KEY,
          value TEXT
        );
        COMMIT;
        """)
        conn.close()

def save_job(job: Job):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    INSERT OR REPLACE INTO jobs (id, command, state, attempts, max_retries, created_at, updated_at, last_error, run_after)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (job.id, job.command, job.state, job.attempts, job.max_retries, job.created_at, job.updated_at, job.last_error, job.run_after))
    conn.commit()
    conn.close()

def enqueue_job(job: Job):
    save_job(job)

def fetch_one_pending_and_lock(backoff_now_iso_fn, now_iso_str=None):
    """
    Atomically fetch one job that is pending or failed but ready (run_after <= now)
    and mark it processing. Return Job or None.
    We use a transaction to avoid duplicate pickups.
    """
    import time
    now_iso_str = now_iso_str or now_iso()
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("BEGIN IMMEDIATE;")  # acquire a write lock so other writers/transactions wait
        cur.execute("""
            SELECT * FROM jobs WHERE state IN ('pending','failed') AND run_after <= ?
            ORDER BY created_at ASC LIMIT 1
        """, (now_iso_str,))
        row = cur.fetchone()
        if not row:
            conn.commit()
            return None
        job = Job(
            id=row["id"],
            command=row["command"],
            state="processing",
            attempts=row["attempts"],
            max_retries=row["max_retries"],
            created_at=row["created_at"],
            updated_at=now_iso(),
            last_error=row["last_error"],
            run_after=row["run_after"]
        )
        cur.execute("UPDATE jobs SET state=?, updated_at=? WHERE id=?", (job.state, job.updated_at, job.id))
        conn.commit()
        return job
    finally:
        conn.close()

def update_job_state(job_id, state, attempts=None, last_error=None, run_after=None):
    conn = get_conn()
    cur = conn.cursor()
    parts = []
    params = []
    if state is not None:
        parts.append("state = ?"); params.append(state)
    if attempts is not None:
        parts.append("attempts = ?"); params.append(attempts)
    if last_error is not None:
        parts.append("last_error = ?"); params.append(last_error)
    if run_after is not None:
        parts.append("run_after = ?"); params.append(run_after)
    parts.append("updated_at = ?"); params.append(now_iso())
    sql = "UPDATE jobs SET " + ", ".join(parts) + " WHERE id = ?"
    params.append(job_id)
    cur.execute(sql, tuple(params))
    conn.commit()
    conn.close()

def list_jobs(state=None):
    conn = get_conn()
    cur = conn.cursor()
    if state:
        cur.execute("SELECT * FROM jobs WHERE state=? ORDER BY created_at", (state,))
    else:
        cur.execute("SELECT * FROM jobs ORDER BY created_at")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_job(job_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM jobs WHERE id=?", (job_id,))
    r = cur.fetchone()
    conn.close()
    return dict(r) if r else None

# Config helpers
def set_config(key, value):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

def get_config(key, default=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT value FROM config WHERE key=?", (key,))
    r = cur.fetchone()
    conn.close()
    return r["value"] if r else default
