"""A receipt once more."""
import logging

from settlement_worker.vat_reprints import store

log = logging.getLogger("reprints")


def print_again(conn, receipts, message):
    """message: {"order", "day"}. Prints each line with the rate and the tax it was sold with. Returns the ids."""
    lines = receipts.execute("SELECT * FROM lines WHERE order_no = ? ORDER BY id", (message["order"],)).fetchall()
    made = []
    with conn:
        for line in lines:
            ident = store.next_id(conn, "prints", "VP")
            conn.execute("INSERT INTO prints VALUES (?, ?, ?, ?, ?, ?)",
                         (ident, line["order_no"], line["id"], line["percent"], line["vat"], message["day"]))
            made.append(ident)
            log.info("line printed again print=%s order=%s line=%s percent=%d vat=%d", ident, line["order_no"], line["id"],
                     line["percent"], line["vat"])
    return made
