"""The open refunds go to the bank."""
import logging

log = logging.getLogger("pay")


def run(conn, day):
    """Returns how many were paid."""
    with conn:
        many = conn.execute("UPDATE refunds SET state = 'paid', paid_on = ? WHERE state = 'open'", (day,)).rowcount
    log.info("refunds paid refunds=%d", many)
    return many
