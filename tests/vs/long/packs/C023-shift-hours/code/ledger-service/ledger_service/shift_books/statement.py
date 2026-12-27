"""The statement of a Monday: what was booked in the week before."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, day):
    """A statement for each carrier with entries in the seven days before day. Returns how many."""
    start = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()
    rows = conn.execute("SELECT carrier, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY carrier "
                        "ORDER BY carrier", (start, day)).fetchall()
    with conn:
        for row in rows:
            ident = "WS-%s-%s" % (row["carrier"], start.replace("-", ""))
            conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)",
                         (ident, row["carrier"], start, row["cents"], day))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
    return len(rows)
