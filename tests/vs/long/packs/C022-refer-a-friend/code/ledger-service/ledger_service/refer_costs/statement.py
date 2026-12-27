"""The statement of a week, sent on Monday."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, day):
    """The entries of the week before day. Returns the id, or None when it was sent already."""
    first = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()
    ident = "ST-%s" % first.replace("-", "")
    if conn.execute("SELECT 1 FROM statements WHERE id = ?", (ident,)).fetchone():
        return None
    cents = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM entries WHERE day >= ? AND day < ?", (first, day)).fetchone()[0]
    with conn:
        conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?)", (ident, first, cents, day))
    log.info("statement sent statement=%s cents=%d", ident, cents)
    return ident
