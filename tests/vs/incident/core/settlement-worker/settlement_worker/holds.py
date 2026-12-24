"""Settlements that wait for a person or a date."""
import datetime as dt
import logging

from settlement_worker import calendar

log = logging.getLogger("holds")

SCHEMA = """
CREATE TABLE IF NOT EXISTS holds (job TEXT PRIMARY KEY, reason TEXT NOT NULL, until TEXT);
"""


#+ 2025-06-18 holds: keep a settlement back with a reason
def place(conn, job, reason, until=None):
    conn.execute("INSERT OR REPLACE INTO holds VALUES (?, ?, ?)", (job, reason, until))
    log.info("settlement held job=%s reason=%s", job, reason)


def held(conn, job):
    return conn.execute("SELECT 1 FROM holds WHERE job = ?", (job,)).fetchone() is not None
#-

#+ 2025-07-31 holds: a hold with a date ends on its own
def release_due(conn, today):
    rows = conn.execute("SELECT job FROM holds WHERE until IS NOT NULL AND until <= ?", (today,)).fetchall()
    for row in rows:
        conn.execute("DELETE FROM holds WHERE job = ?", (row[0],))
    return [row[0] for row in rows]
#-

#+ 2025-12-11 holds: new merchants wait three banking days
def new_merchant_until(first_seen, days=3):
    day = dt.date.fromisoformat(first_seen)
    for _ in range(days):
        day = calendar.next_banking_day(day)
    return day.isoformat()
#-
