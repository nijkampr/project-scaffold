"""The statement of a week, one for each shop."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, day):
    """The entries of the seven days before day. Returns the ids of the statements."""
    first = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()
    made = []
    with conn:
        for row in conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop "
                                "ORDER BY shop", (first, day)).fetchall():
            made.append("SM-%s-%s" % (row["shop"], first.replace("-", "")))
            conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)",
                         (made[-1], row["shop"], first, row["cents"], day))
            log.info("statement sent statement=%s cents=%d", made[-1], row["cents"])
    return made
