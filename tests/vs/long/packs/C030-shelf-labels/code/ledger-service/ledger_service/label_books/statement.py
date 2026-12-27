"""The statement of a week to each shop."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, monday):
    """The statements of the week before a Monday. A week that has its statement is left alone."""
    start = (dt.date.fromisoformat(monday) - dt.timedelta(days=7)).isoformat()
    made = []
    with conn:
        for row in conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop "
                                "ORDER BY shop", (start, monday)).fetchall():
            ident = "SV-%s-%s" % (row["shop"], start.replace("-", ""))
            done = conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)",
                                (ident, row["shop"], start, row["cents"], monday))
            if done.rowcount:
                log.info("statement sent statement=%s cents=%d", ident, row["cents"])
                made.append(ident)
    return made
