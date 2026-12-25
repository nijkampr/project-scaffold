"""The statement a shop gets each Monday: what was booked on it in the week before."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, monday):
    """Returns the ids of the statements it made."""
    start = (dt.date.fromisoformat(monday) - dt.timedelta(days=7)).isoformat()
    rows = conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop ORDER BY shop",
                        (start, monday)).fetchall()
    made = []
    with conn:
        for row in rows:
            ident = "RS-%s-%s" % (row["shop"], start.replace("-", ""))
            if conn.execute("SELECT 1 FROM statements WHERE id = ?", (ident,)).fetchone():
                continue
            conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["shop"], start, row["cents"], monday))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
            made.append(ident)
    return made
