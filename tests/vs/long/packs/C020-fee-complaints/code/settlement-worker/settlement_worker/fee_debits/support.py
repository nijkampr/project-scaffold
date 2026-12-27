"""Money back from the support screen: a credit for a charge the bank already has."""
import logging

from settlement_worker.fee_debits import store

log = logging.getLogger("support")


class Refused(Exception):
    """Money that cannot be given back this way."""


def pay_back(conn, charge, why, who, day):
    """Gives back what a collected charge took, once. Returns the id of the credit."""
    with conn:
        row = conn.execute("SELECT * FROM charges WHERE id = ?", (charge,)).fetchone()
        if row is None or row["state"] != "collected":
            raise Refused("nothing was taken under %s: an open charge is dropped instead" % charge)
        if conn.execute("SELECT 1 FROM credits WHERE charge = ?", (charge,)).fetchone():
            raise Refused("%s was given back before" % charge)
        ident = store.next_credit(conn)
        conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?)", (ident, charge, row["cents"], day, why, who))
    log.info("paid back credit=%s charge=%s order=%s cents=%d why=%s", ident, charge, row["order_no"], row["cents"],
             why.replace(" ", "_"))
    return ident
