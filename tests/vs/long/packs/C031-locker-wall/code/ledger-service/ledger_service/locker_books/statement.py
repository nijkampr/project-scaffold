"""The statement of a week for each shop, on Monday."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, day):
    """The statements of the week before the Monday day. Returns their ids."""
    monday = dt.date.fromisoformat(day) - dt.timedelta(days=7)
    made = []
    with conn:
        rows = conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop "
                            "ORDER BY shop", (str(monday), day)).fetchall()
        for row in rows:
            ident = "%s-%s-%s" % ("SB", row["shop"], str(monday).replace("-", ""))
            conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)",
                         (ident, row["shop"], str(monday), row["cents"], day))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
            made.append(ident)
    return made
