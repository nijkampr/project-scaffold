"""What the phones of the drivers send in."""
import logging

log = logging.getLogger("intake")


class Refused(Exception):
    """A report that cannot be kept."""


def delivery(conn, ident, order_no, part, hall, day, at):
    """A van reached the door. The same report sent twice is kept once. Returns whether it was new."""
    if part < 1:
        raise Refused("no van %s of an order" % part)
    with conn:
        new = conn.execute("INSERT OR IGNORE INTO deliveries VALUES (?, ?, ?, ?, ?, ?)",
                           (ident, order_no, part, hall, day, at)).rowcount
    if new:
        log.info("delivery reported delivery=%s order=%s part=%d hall=%s", ident, order_no, part, hall)
    return bool(new)
