"""The nightly run: a parcel whose time is over is no longer to be had."""
import logging

log = logging.getLogger("expire")


def run(conn, day):
    """Marks what was still waiting when its time ran out before day. Returns how many."""
    with conn:
        many = conn.execute("UPDATE parcels SET state = 'expired', done_at = until WHERE state = 'waiting' AND until < ?",
                            (day + "T00:00:00Z",)).rowcount
    log.info("expired parcels=%d day=%s", many, day)
    return many
