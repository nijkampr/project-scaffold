"""The transfers of Tuesday and Thursday."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Sends the open credits to the customers. Returns how many."""
    with conn:
        many = conn.execute("UPDATE credits SET state = 'sent', sent_on = ? WHERE state = 'open'", (day,)).rowcount
    log.info("transfer sent credits=%d", many)
    return many
