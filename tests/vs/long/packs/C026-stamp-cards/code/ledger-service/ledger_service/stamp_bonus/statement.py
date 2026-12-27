"""The bonus statement of each shop, on Monday."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, day):
    """One statement a shop for what is on no statement yet and happened before day. Returns their ids."""
    start = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()
    made = []
    with conn:
        for shop, cents in conn.execute("SELECT shop, SUM(cents) FROM entries WHERE statement IS NULL AND day < ? "
                                        "GROUP BY shop ORDER BY shop", (day,)).fetchall():
            ident = "BS-%s-%s" % (shop, start.replace("-", ""))
            conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, start, cents, day))
            conn.execute("UPDATE entries SET statement = ? WHERE statement IS NULL AND day < ? AND shop = ?",
                         (ident, day, shop))
            log.info("statement sent statement=%s cents=%d", ident, cents)
            made.append(ident)
    return made
