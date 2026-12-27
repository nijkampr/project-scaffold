"""What the refunds send for each report."""
import logging

log = logging.getLogger("feed")


def take(conn, message):
    """message: report, order, carrier, delivered_day, value_cents, in_time and day."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO damages VALUES (?, ?, ?, ?, ?, ?, ?)", (
            message["report"], message["order"], message["carrier"], message["delivered_day"], message["value_cents"],
            message["in_time"], message["day"]))
    log.info("damage taken report=%s order=%s carrier=%s delivered=%s value=%d in_time=%d", message["report"],
             message["order"], message["carrier"], message["delivered_day"], message["value_cents"], message["in_time"])
