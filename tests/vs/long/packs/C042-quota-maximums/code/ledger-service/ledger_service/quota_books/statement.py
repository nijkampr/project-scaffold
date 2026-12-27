"""The statement of a week, per shop."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, day):
    """Sends the statements of the week that ended before a Monday. Returns (shop, cents) of each."""
    first = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()
    rows = conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop ORDER BY shop",
                        (first, day)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?)", (row["shop"], first, row["cents"], day))
            log.info("statement sent shop=%s week=%s cents=%d", row["shop"], first, row["cents"])
    return [(row["shop"], row["cents"]) for row in rows]
