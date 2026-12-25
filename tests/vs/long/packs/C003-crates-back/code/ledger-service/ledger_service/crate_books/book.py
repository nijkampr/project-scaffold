"""The nightly run: an entry for every refund the settlement worker made."""
import logging

from ledger_service.crate_books import store

log = logging.getLogger("book")


def shop_of(conn, row):
    """The shop a refund is booked to."""
    charge = conn.execute("SELECT shop FROM entries WHERE order_no = ? AND kind = 'charge'", (row["order_no"],)).fetchone()
    return charge["shop"]


def run(conn, day):
    """Books what came in and has no entry yet. Returns the ids of the entries."""
    made = []
    with conn:
        for row in conn.execute("SELECT * FROM incoming WHERE ref NOT IN (SELECT ref FROM entries) ORDER BY ref").fetchall():
            shop = shop_of(conn, row)
            ident = store.add(conn, shop, "refund", row["ref"], row["order_no"], -row["cents"], day)
            log.info("entry booked entry=%s kind=refund ref=%s shop=%s cents=%d", ident, row["ref"], shop, -row["cents"])
            made.append(ident)
    return made
