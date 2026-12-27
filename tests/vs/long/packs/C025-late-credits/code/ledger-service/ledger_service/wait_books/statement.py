"""The statement of an account: what was booked in the week that ended."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, monday):
    """Sends the statements of the week before monday. Returns their ids."""
    first = (dt.date.fromisoformat(monday) - dt.timedelta(days=7)).isoformat()
    made = []
    with conn:
        rows = conn.execute("SELECT account, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY account "
                            "ORDER BY account", (first, monday)).fetchall()
        for row in rows:
            ident = "WS-%s-%s" % (row["account"], first.replace("-", ""))
            if conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)",
                            (ident, row["account"], first, row["cents"], monday)).rowcount:
                log.info("statement sent statement=%s cents=%d", ident, row["cents"])
                made.append(ident)
    return made
