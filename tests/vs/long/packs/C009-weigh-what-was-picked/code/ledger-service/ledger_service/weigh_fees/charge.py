"""The nightly run: the weighing fee of each order that was settled and has not paid it."""
import logging

log = logging.getLogger("charge")


def run(conn, day, cents):
    """Returns the orders that were charged."""
    rows = conn.execute("SELECT order_no, MIN(shop) AS shop FROM settled WHERE day <= ? AND order_no NOT IN "
                        "(SELECT order_no FROM fees) GROUP BY order_no ORDER BY order_no", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("INSERT INTO fees VALUES (?, ?, ?, ?)", (row["order_no"], row["shop"], cents, day))
            log.info("fee charged order=%s shop=%s cents=%d", row["order_no"], row["shop"], cents)
    return [row["order_no"] for row in rows]
