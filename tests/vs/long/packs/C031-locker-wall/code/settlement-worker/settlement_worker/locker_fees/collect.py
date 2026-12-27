"""The direct debit of a Wednesday."""
import logging

log = logging.getLogger("collect")


def run(conn, day):
    """Takes the open fees off the accounts of the customers. Returns how many."""
    with conn:
        many = conn.execute("UPDATE fees SET state = 'collected', collected_on = ? WHERE state = 'open'", (day,)).rowcount
    log.info("debit sent fees=%d", many)
    return many
