"""The nightly run: books the lines of the pay run that have no entry yet."""
import logging

from ledger_service.shift_books import store

log = logging.getLogger("book")


def run(conn, lines, day):
    """Books what the pay run made up to day. Returns the ids of the entries."""
    made = []
    with conn:
        for row in lines.execute("SELECT * FROM lines WHERE made_on <= ? ORDER BY CAST(substr(id, 4) AS INTEGER)",
                                 (day,)).fetchall():
            if conn.execute("SELECT 1 FROM entries WHERE ref = ?", (row["id"],)).fetchone():
                continue
            ident = store.add(conn, row["carrier"], row["driver"], "correction" if row["corrects"] else "pay", row["id"],
                              row["from_at"], row["day"], row["cents"], day)
            log.info("entry booked entry=%s ref=%s carrier=%s cents=%d", ident, row["id"], row["carrier"], row["cents"])
            made.append(ident)
    log.info("book finished day=%s entries=%d", day, len(made))
    return made
