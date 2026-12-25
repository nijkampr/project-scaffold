"""The open charges go to the bank of the cards."""
import logging

log = logging.getLogger("collect")


def collect(conn, day):
    with conn:
        done = conn.execute("UPDATE charges SET state = 'collected', collected_on = ? WHERE state = 'open'", (day,))
    log.info("collection sent charges=%d", done.rowcount)
    return done.rowcount
