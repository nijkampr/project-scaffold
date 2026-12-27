"""The statement of a Monday: what each shop was booked in the week before."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def run(conn, day):
    start = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()
    made = []
    with conn:
        for row in conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop "
                                "ORDER BY shop", (start, day)).fetchall():
            ident = "AS-%s-%s" % (row["shop"], start.replace("-", ""))
            conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["shop"], start, row["cents"], day))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
            made.append(ident)
    return made
