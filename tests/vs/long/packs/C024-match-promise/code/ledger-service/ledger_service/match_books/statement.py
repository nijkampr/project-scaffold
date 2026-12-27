"""The statements of a Monday."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, day):
    """A statement for each shop over the week before day. Returns how many."""
    start = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()
    rows = conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop ORDER BY shop",
                        (start, day)).fetchall()
    with conn:
        for row in rows:
            ident = "MT-%s-%s" % (row["shop"], start.replace("-", ""))
            conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["shop"], start, row["cents"], day))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
    return len(rows)
