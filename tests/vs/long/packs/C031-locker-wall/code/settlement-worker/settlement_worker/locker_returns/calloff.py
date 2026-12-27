"""A driver at a wall who finds that there is nothing to take back."""
import logging

log = logging.getLogger("calloff")


def run(conn, ident):
    """Calls off an open return. Returns 1 when it did, 0 when the return is not open any more."""
    with conn:
        many = conn.execute("UPDATE returns SET state = 'called_off' WHERE id = ? AND state = 'open'", (ident,)).rowcount
    log.info("return called off return=%s done=%d", ident, many)
    return many
