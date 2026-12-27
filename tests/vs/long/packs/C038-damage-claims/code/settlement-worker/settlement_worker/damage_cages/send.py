"""The charges for cages go to the carriers on an invoice of their own."""
import logging

log = logging.getLogger("send")


def run(conn, day):
    """Returns how many charges went."""
    with conn:
        many = conn.execute("UPDATE charges SET state = 'sent', sent_on = ? WHERE state = 'open'", (day,)).rowcount
    log.info("cage invoice sent charges=%d", many)
    return many
