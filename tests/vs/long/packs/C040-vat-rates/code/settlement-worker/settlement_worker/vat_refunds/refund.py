"""Money back for a line, with its tax."""
import logging

from settlement_worker.vat_refunds import store

log = logging.getLogger("refunds")


def vat_of(cents, percent):
    """The tax inside an amount that has it in: to the cent, half a cent up."""
    return (2 * cents * percent + 100 + percent) // (2 * (100 + percent))


def given(conn, line):
    """What a line has had back and not taken back again, in cents."""
    return conn.execute("SELECT COALESCE(SUM(CASE WHEN kind = 'refund' THEN cents ELSE -cents END), 0) FROM refunds "
                        "WHERE line = ?", (line,)).fetchone()[0]


def make(conn, receipts, message):
    """A refund as support asks it. message: {"line", "cents", "day"}. receipts: the store of the checkout.
    Returns the id of the refund, or nothing when there is nothing left to give."""
    line = receipts.execute("SELECT * FROM lines WHERE id = ?", (message["line"],)).fetchone()
    log.info("refund asked line=%s cents=%d", message["line"], message["cents"])
    with conn:
        cents = message["cents"]
        vat = vat_of(cents, line["percent"])
        if cents <= 0:
            return None
        ident = store.next_id(conn, "refunds", "VF")
        conn.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, 'refund', ?, ?, ?, ?, NULL)", (
            ident, line["id"], line["order_no"], line["shop"], line["percent"], cents, vat, message["day"]))
    log.info("refund made refund=%s line=%s order=%s cents=%d vat=%d", ident, line["id"], line["order_no"], cents, vat)
    return ident


def take_back(conn, message):
    """A refund that should not have gone out. message: {"refund", "day"}. The money and the tax count again.
    Returns the id of the row, or nothing when it was taken back before."""
    row = conn.execute("SELECT * FROM refunds WHERE id = ? AND kind = 'refund'", (message["refund"],)).fetchone()
    if row is None or conn.execute("SELECT 1 FROM refunds WHERE of_refund = ?", (row["id"],)).fetchone():
        return None
    with conn:
        ident = store.next_id(conn, "refunds", "VF")
        conn.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, 'reversal', ?, ?, ?, ?, ?)", (
            ident, row["line"], row["order_no"], row["shop"], row["percent"], row["cents"], row["vat"], message["day"],
            row["id"]))
    log.info("refund taken back refund=%s of=%s order=%s cents=%d vat=%d", ident, row["id"], row["order_no"],
             row["cents"], row["vat"])
    return ident
