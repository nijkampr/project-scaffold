"""Takes in the feed of settlement."""
import logging

log = logging.getLogger("intake")

KINDS = ("charge", "credit")


class Refused(Exception):
    """A message the books cannot read."""


def take(conn, msg, source, order_no, kind, cents, day):
    """Keeps a message as it came. A msg that is in the store already is not kept again. Returns whether it was new."""
    if kind not in KINDS:
        raise Refused("%s: no message of the kind %s" % (msg, kind))
    if cents <= 0:
        raise Refused("%s: an amount of %s" % (msg, cents))
    with conn:
        return bool(conn.execute("INSERT OR IGNORE INTO messages VALUES (?, ?, ?, ?, ?, ?)",
                                 (msg, source, order_no, kind, cents, day)).rowcount)
