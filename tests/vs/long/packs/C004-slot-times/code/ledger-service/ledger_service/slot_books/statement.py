"""The weekly statement of a shop."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, monday):
    """A statement per shop of the entries of the week before. Returns how many."""
    week = (dt.date.fromisoformat(monday) - dt.timedelta(days=7)).isoformat()
    rows = conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop "
                        "ORDER BY shop", (week, monday)).fetchall()
    with conn:
        for row in rows:
            ident = "ST-%s-%s" % (row["shop"], week.replace("-", ""))
            conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["shop"], week, row["cents"], monday))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
    return len(rows)
