"""What the refund desk tells us."""
import logging

log = logging.getLogger("feed")


def take(conn, message):
    """message: {"refund", "order", "kind", "reason", "cents", "day"}. kind: "order" or "line"."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO refunds VALUES (?, ?, ?, ?, ?)",
                     (message["refund"], message["order"], message["kind"], message["reason"], message["day"]))
    log.info("refund booked refund=%s order=%s kind=%s cents=%d reason=%s", message["refund"], message["order"],
             message["kind"], message["cents"], message["reason"])
