"""The statement of a Monday: each carrier gets the sum of the week before."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, day):
    monday = dt.date.fromisoformat(day)
    first = (monday - dt.timedelta(days=7)).isoformat()
    rows = conn.execute("SELECT carrier, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY carrier "
                        "ORDER BY carrier", (first, day)).fetchall()
    with conn:
        for row in rows:
            ident = "ST-%s-%s" % (row["carrier"], first.replace("-", ""))
            conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)",
                         (ident, row["carrier"], first, row["cents"], day))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
    return len(rows)
