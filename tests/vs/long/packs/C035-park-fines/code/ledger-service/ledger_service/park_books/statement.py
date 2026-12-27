"""Monday: each account gets its entries of the week before."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def run(conn, day):
    """One statement per account for the seven days before the day. Returns the ids."""
    start = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()
    made = []
    rows = conn.execute("SELECT account, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY account "
                        "ORDER BY account", (start, day)).fetchall()
    for row in rows:
        ident = "PS-%s-%s" % (row["account"], start.replace("-", ""))
        if conn.execute("SELECT 1 FROM statements WHERE id = ?", (ident,)).fetchone():
            continue
        conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["account"], start, row["cents"], day))
        log.info("statement sent statement=%s cents=%d", ident, row["cents"])
        made.append(ident)
    conn.commit()
    return made
