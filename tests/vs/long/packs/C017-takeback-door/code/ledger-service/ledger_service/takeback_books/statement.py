"""The statement of a shop, each Monday over the week before."""
import datetime as dt
import logging

log = logging.getLogger("statement")


def close(conn, day):
    """Returns the ids of the statements made."""
    first = (dt.date.fromisoformat(day) - dt.timedelta(days=7)).isoformat()
    made = []
    with conn:
        rows = conn.execute("SELECT shop, SUM(cents) cents, SUM(vat) vat FROM entries WHERE day >= ? AND day < ? "
                            "GROUP BY shop ORDER BY shop", (first, day)).fetchall()
        for row in rows:
            ident = "BS-%s-%s" % (row["shop"], first.replace("-", ""))
            if conn.execute("SELECT 1 FROM statements WHERE id = ?", (ident,)).fetchone():
                continue
            conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?, ?)", (
                ident, row["shop"], first, row["cents"], row["vat"], day))
            log.info("statement sent statement=%s cents=%d vat=%d", ident, row["cents"], row["vat"])
            made.append(ident)
    return made
