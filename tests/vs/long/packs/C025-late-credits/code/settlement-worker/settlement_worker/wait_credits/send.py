"""The open credits go to the customers on Monday."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Returns how many went."""
    with conn:
        many, cents = conn.execute("SELECT COUNT(*), COALESCE(SUM(cents), 0) FROM credits WHERE state = 'open'").fetchone()
        conn.execute("UPDATE credits SET state = 'sent', sent_on = ? WHERE state = 'open'", (day,))
    log.info("transfer sent credits=%d cents=%d", many, cents)
    return many
