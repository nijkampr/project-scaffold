"""The nightly writing of statement lines."""
import logging

log = logging.getLogger("write")


def run(conn, day):
    """Writes a line for each price that came before day and has none yet. Returns the orders."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM feed WHERE day < ? AND order_no NOT IN (SELECT order_no FROM lines) "
                            "ORDER BY order_no", (day,)).fetchall()
        for row in rows:
            conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?)", (row["order_no"], row["customer"], row["cents"], day))
            log.info("line written order=%s customer=%s cents=%d", row["order_no"], row["customer"], row["cents"])
            made.append(row["order_no"])
    return made
