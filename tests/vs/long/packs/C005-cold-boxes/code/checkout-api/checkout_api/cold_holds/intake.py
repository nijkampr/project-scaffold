"""A reading of a logger, as it comes in."""
import logging

log = logging.getLogger("intake")


def take(conn, message, received):
    """message: {"reading", "logger", "box", "temp", "measured"} as the logger sends it, temp in tenths of a degree.
    received: when it came in. Returns the order it belongs to, or None."""
    if conn.execute("SELECT 1 FROM readings WHERE id = ?", (message["reading"],)).fetchone():
        return None
    at = message["measured"]
    row = conn.execute("SELECT order_no FROM packings WHERE box = ? AND packed_at <= ? ORDER BY packed_at DESC LIMIT 1",
                       (message["box"], at)).fetchone()
    if row is None:
        log.warning("reading without a packing reading=%s box=%s", message["reading"], message["box"])
        return None
    with conn:
        conn.execute("INSERT INTO readings VALUES (?, ?, ?, ?, ?, ?)", (
            message["reading"], message["logger"], message["box"], row["order_no"], message["temp"], at))
    log.info("reading taken reading=%s box=%s logger=%s temp=%d measured=%s", message["reading"], message["box"],
             message["logger"], message["temp"], message["measured"])
    return row["order_no"]
