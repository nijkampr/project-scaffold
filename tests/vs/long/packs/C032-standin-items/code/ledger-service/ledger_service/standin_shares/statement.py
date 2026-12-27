"""The statement of a week for each shop."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, monday):
    """A statement per shop for the seven days before monday, once. Returns their ids."""
    week = str(dt.date.fromisoformat(monday) - dt.timedelta(days=7))
    made = []
    with conn:
        for row in conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop "
                                "ORDER BY shop", (week, monday)).fetchall():
            ident = "TS-%s-%s" % (row["shop"], week.replace("-", ""))
            if conn.execute("SELECT 1 FROM statements WHERE id = ?", (ident,)).fetchone():
                continue
            conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["shop"], week, row["cents"], monday))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
            made.append(ident)
    return made
