"""What comes over the feed, the nightly booking and the statement of the week."""
import datetime
import logging

from ledger_service.meal_books import store

log = logging.getLogger("book")


def take(conn, ref, order, sku, supplier, cents, kind, day):
    """A row of the feed, once: a share, what is taken back of it, or an amount of the old purchase system."""
    with conn:
        new = conn.execute("INSERT OR IGNORE INTO incoming VALUES (?, ?, ?, ?, ?, ?, ?)",
                           (ref, order, sku, supplier, cents, kind, day)).rowcount
    if new:
        log.info("share taken ref=%s order=%s supplier=%s kind=%s cents=%d", ref, order or "-", supplier, kind, cents)


def book(conn, day):
    """Books what came in and has no entry yet. An entry is what we owe the supplier. Returns the ids."""
    rows = conn.execute("SELECT * FROM incoming WHERE ref NOT IN (SELECT ref FROM entries) "
                        "ORDER BY length(ref), ref").fetchall()
    made = []
    with conn:
        for row in rows:
            cents = row["cents"]
            ident = store.add(conn, row["supplier"], row["ref"], cents, "booked", day)
            log.info("entry booked entry=%s ref=%s supplier=%s cents=%d", ident, row["ref"], row["supplier"], cents)
            made.append(ident)
    return made


def statement(conn, day):
    """The statement of the seven days before a Monday, one per supplier. Returns the ids."""
    start = (datetime.date.fromisoformat(day) - datetime.timedelta(days=7)).isoformat()
    made = []
    with conn:
        for row in conn.execute("SELECT supplier, SUM(cents) AS cents FROM entries WHERE day >= ? AND day < ? GROUP BY "
                                "supplier ORDER BY supplier", (start, day)).fetchall():
            ident = "ST-%s-%s" % (row["supplier"], start.replace("-", ""))
            if conn.execute("INSERT OR IGNORE INTO statements VALUES (?, ?, ?, ?, ?)",
                            (ident, row["supplier"], start, row["cents"], day)).rowcount:
                log.info("statement sent statement=%s cents=%d", ident, row["cents"])
                made.append(ident)
    return made
