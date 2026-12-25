"""What the bank says about a charge."""
import logging

log = logging.getLogger("bank")


def answer(conn, charge, result, day):
    """result: "paid" or "failed". Only a charge that waits is changed."""
    with conn:
        row = conn.execute("SELECT * FROM charges WHERE id = ? AND state = 'pending'", (charge,)).fetchone()
        if row is None:
            return False
        conn.execute("UPDATE charges SET state = ?, answered_on = ? WHERE id = ?", (result, day, charge))
    log.info("bank answered charge=%s result=%s", charge, result)
    return True
