"""A free delivery that was promised to a customer."""
import logging

log = logging.getLogger("waivers")


def apply(conn, row, cents, day):
    """The price of an order once a waiver of its customer is used on it, and the id of the waiver or None. The oldest one
    goes first."""
    found = conn.execute("SELECT id FROM waivers WHERE customer = ? AND state = 'open' AND given_on <= ? "
                         "ORDER BY given_on, id LIMIT 1", (row["customer"], day)).fetchone()
    if found is None:
        return cents, None
    conn.execute("UPDATE waivers SET state = 'used', used_for = ? WHERE id = ?", (row["order_no"], found["id"]))
    log.info("waiver used waiver=%s order=%s", found["id"], row["order_no"])
    return 0, found["id"]
