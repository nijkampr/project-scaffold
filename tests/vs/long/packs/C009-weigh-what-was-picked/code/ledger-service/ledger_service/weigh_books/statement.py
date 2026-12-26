"""On Monday: what each shop had in the week before."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, today):
    """Sends the statements of the week before today, a Monday. Returns their ids."""
    day = dt.date.fromisoformat(today)
    start = (day - dt.timedelta(days=7)).isoformat()
    made = []
    with conn:
        for row in conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop "
                                "ORDER BY shop", (start, today)).fetchall():
            ident = "WT-%s-%s" % (row["shop"], start.replace("-", ""))
            conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["shop"], start, row["cents"], today))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
            made.append(ident)
    return made
