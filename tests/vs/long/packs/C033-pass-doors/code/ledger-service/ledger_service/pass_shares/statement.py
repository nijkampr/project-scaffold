"""On Monday each shop gets the sum of the week before."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, monday):
    start = (dt.date.fromisoformat(monday) - dt.timedelta(days=7)).isoformat()
    made = []
    for shop, cents in conn.execute("SELECT shop, SUM(cents) FROM entries WHERE day >= ? AND day < ? GROUP BY shop "
                                    "ORDER BY shop", (start, monday)).fetchall():
        ident = "PT-%s-%s" % (shop, start.replace("-", ""))
        conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, start, cents, monday))
        log.info("statement sent statement=%s cents=%d", ident, cents)
        made.append(ident)
    return made
