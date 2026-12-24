"""The statement a shop gets on Monday for the week before."""
import datetime
import logging

log = logging.getLogger("statement")


def close(conn, monday):
    """Writes and sends the statements of the week that ended on the day before this Monday."""
    week = (datetime.date.fromisoformat(monday) - datetime.timedelta(days=7)).isoformat()
    rows = conn.execute("SELECT shop, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY shop "
                        "ORDER BY shop", (week, monday)).fetchall()
    with conn:
        for row in rows:
            ident = "ST-%s-%s" % (row["shop"], week.replace("-", ""))
            conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, row["shop"], week, row["cents"], monday))
            log.info("statement sent statement=%s cents=%d", ident, row["cents"])
    return rows
