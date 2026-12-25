"""The statement of a week for each hall."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, monday):
    """Writes the statement of the week before that Monday. Returns the ids."""
    start = (dt.date.fromisoformat(monday) - dt.timedelta(days=7)).isoformat()
    made = []
    with conn:
        for row in conn.execute("SELECT hall, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY hall "
                                "ORDER BY hall", (start, monday)).fetchall():
            ident = "HS-%s-%s" % (row["hall"], start.replace("-", ""))
            if conn.execute("SELECT 1 FROM statements WHERE id = ?", (ident,)).fetchone():
                continue
            conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["hall"], start, row["cents"], monday))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
            made.append(ident)
    return made
