"""The statements of a Monday."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, monday):
    """A statement per supplier for the seven days before monday. Returns their ids."""
    start = (dt.date.fromisoformat(monday) - dt.timedelta(days=7)).isoformat()
    rows = conn.execute("SELECT supplier, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY supplier "
                        "ORDER BY supplier", (start, monday)).fetchall()
    made = []
    with conn:
        for row in rows:
            ident = "SS-%s-%s" % (row["supplier"], start.replace("-", ""))
            conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)",
                         (ident, row["supplier"], start, row["cents"], monday))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
            made.append(ident)
    return made
