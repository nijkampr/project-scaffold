"""Nightly run: compare closed jobs with the ledger and report gaps."""
import logging
import sqlite3
import time

log = logging.getLogger("reconcile")


def run(conn, ledger_entries):
    log.info("reconcile started")
    gaps = []
    for row in conn.execute("SELECT job, entry_id FROM jobs WHERE status = 'settled'"):
        if row["entry_id"] not in ledger_entries:
            gaps.append(row["job"])
    log.info("reconcile finished checked=%d gaps=%d", len(ledger_entries), len(gaps))
    return gaps


def with_lock_retry(action, job="-", attempts=3, pause=0.0):
    for attempt in range(1, attempts + 1):
        try:
            return action()
        except sqlite3.OperationalError as exc:
            log.error("%s job=%s attempt=%d of=%d", exc, job, attempt, attempts)
            time.sleep(pause)
    raise sqlite3.OperationalError("database is locked")
