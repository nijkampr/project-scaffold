"""The nightly run: the income of the charges."""
import logging

from ledger_service.plan_books import store

log = logging.getLogger("book")


def run(conn, day):
    """Books what has no entry yet. Returns the ids of the entries."""
    made = []
    with conn:
        for row in conn.execute("SELECT * FROM incoming WHERE day < ? AND charge NOT IN (SELECT charge FROM entries) "
                                "ORDER BY charge", (day,)).fetchall():
            ident = store.add(conn, row["charge"], "income", row["cents"], day)
            log.info("entry booked entry=%s kind=income charge=%s cents=%d", ident, row["charge"], row["cents"])
            made.append(ident)
    log.info("run finished day=%s entries=%d", day, len(made))
    return made


def stop(conn, charge, day):
    """A charge that is given back, from a day on. Books the correction when there is income already."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO stopped VALUES (?, ?)", (charge, day))
        booked = conn.execute("SELECT SUM(cents) FROM entries WHERE charge = ?", (charge,)).fetchone()[0]
        if not booked:
            return None
        ident = store.add(conn, charge, "correction", -booked, day)
    log.info("entry booked entry=%s kind=correction charge=%s cents=%d", ident, charge, -booked)
    return ident
