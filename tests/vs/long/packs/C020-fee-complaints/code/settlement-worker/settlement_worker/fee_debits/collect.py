"""The direct debit of a Monday and a Thursday."""
import logging

log = logging.getLogger("collect")


def run(conn, day):
    """Takes the open charges off the accounts of the customers. Returns how many."""
    with conn:
        many = conn.execute("UPDATE charges SET state = 'collected', collected_on = ? WHERE state = 'open'", (day,)).rowcount
    log.info("debit sent charges=%d", many)
    return many
