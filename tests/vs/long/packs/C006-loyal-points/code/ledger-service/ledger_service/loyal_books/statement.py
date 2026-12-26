"""Monday: each shop gets a statement of the week before, and the money moves."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, day):
    """day: the Monday. Returns the ids of the statements."""
    first = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()
    made = []
    with conn:
        for row in conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop "
                                "ORDER BY shop", (first, day)).fetchall():
            ident = "ST-%s-%s" % (row["shop"], first.replace("-", ""))
            if conn.execute("SELECT 1 FROM statements WHERE id = ?", (ident,)).fetchone():
                continue
            conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["shop"], first, row["cents"], day))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
            made.append(ident)
    return made
