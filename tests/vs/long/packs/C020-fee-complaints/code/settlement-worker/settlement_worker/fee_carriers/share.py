"""The share of the carriers, booked each night."""
import logging

log = logging.getLogger("share")
CENTS = 150


def run(conn, day):
    """One share for an order: the carrier of its first van. Returns the orders."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM vans WHERE day < ? AND order_no NOT IN (SELECT order_no FROM shares) "
                            "ORDER BY delivery", (day,)).fetchall()
        for row in rows:
            if row["order_no"] in made:
                continue
            conn.execute("INSERT INTO shares VALUES (?, ?, ?, ?)", (row["order_no"], row["carrier"], CENTS, day))
            log.info("share booked order=%s carrier=%s cents=%d", row["order_no"], row["carrier"], CENTS)
            made.append(row["order_no"])
    return made
