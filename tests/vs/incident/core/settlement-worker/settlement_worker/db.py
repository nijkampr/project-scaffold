"""The worker's own store: jobs, payouts and the dead letter table."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    job TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    currency TEXT NOT NULL,
    merchant TEXT NOT NULL,
    entry_id TEXT,
    attempts INTEGER NOT NULL DEFAULT 0,
    method TEXT
);
CREATE TABLE IF NOT EXISTS dead_letter (
    event_id TEXT PRIMARY KEY,
    job TEXT,
    type TEXT NOT NULL,
    body TEXT NOT NULL,
    code TEXT NOT NULL,
    received_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS seen (event_id TEXT PRIMARY KEY);
"""


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def job_row(conn, job):
    return conn.execute("SELECT * FROM jobs WHERE job = ?", (job,)).fetchone()


def open_job(conn, job, amount_minor, currency, merchant, method=None):
    conn.execute("INSERT OR IGNORE INTO jobs (job, status, amount_minor, currency, merchant, method) "
                 "VALUES (?, 'pending', ?, ?, ?, ?)", (job, amount_minor, currency, merchant, method))


def set_status(conn, job, status, entry_id=None):
    conn.execute("UPDATE jobs SET status = ?, entry_id = COALESCE(?, entry_id) WHERE job = ?", (status, entry_id, job))


def park(conn, event_id, job, kind, body, code, received_at):
    conn.execute(
        "INSERT OR IGNORE INTO dead_letter (event_id, job, type, body, code, received_at) VALUES (?, ?, ?, ?, ?, ?)",
        (event_id, job, kind, body, code, received_at),
    )


def already_seen(conn, event_id):
    return conn.execute("SELECT 1 FROM seen WHERE event_id = ?", (event_id,)).fetchone() is not None


def mark_seen(conn, event_id):
    conn.execute("INSERT OR IGNORE INTO seen (event_id) VALUES (?)", (event_id,))
