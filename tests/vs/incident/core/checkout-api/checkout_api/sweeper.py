"""List orders that have waited longer than the limit."""
import logging

log = logging.getLogger("sweeper")


def sweep(conn, now, settings):
    limit = settings["sweeper.age_seconds"]
    rows = conn.execute("SELECT order_id, created_at FROM orders WHERE status = 'pending'").fetchall()
    old = [(row["order_id"], now - row["created_at"]) for row in rows if now - row["created_at"] > limit]
    for order_id, age in old:
        log.warning("order awaiting completion order=%s age=%ds", order_id, age)
    log.info("sweep finished waiting=%d", len(old))
    return [order_id for order_id, _ in old]
