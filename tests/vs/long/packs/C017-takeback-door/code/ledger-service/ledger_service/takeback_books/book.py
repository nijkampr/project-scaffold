"""The nightly booking of what came in."""
import logging

from ledger_service.takeback_books import store

log = logging.getLogger("book")


def vat_of(cents, percent):
    """The VAT inside an amount, to the cent, half a cent up."""
    return (2 * cents * percent + 100 + percent) // (2 * (100 + percent))


def run(conn, day):
    """Books what came in and has no entry yet. Returns the ids of the entries."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM incoming WHERE day <= ? AND ref NOT IN (SELECT ref FROM entries) ORDER BY ref",
                            (day,)).fetchall()
        for row in rows:
            shop = conn.execute("SELECT shop FROM orders WHERE order_no = ?", (row["order_no"],)).fetchone()["shop"]
            percent = conn.execute("SELECT vat FROM products WHERE sku = ?", (row["sku"],)).fetchone()["vat"]
            ident = store.next_id(conn, "entries", "BE")
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (
                ident, shop, row["ref"], row["order_no"], -row["cents"], -vat_of(row["cents"], percent), day))
            log.info("entry booked entry=%s ref=%s shop=%s cents=%d", ident, row["ref"], shop, -row["cents"])
            made.append(ident)
    return made
