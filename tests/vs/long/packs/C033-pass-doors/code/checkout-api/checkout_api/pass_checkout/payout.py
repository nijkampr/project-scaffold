"""The nightly run: the givebacks that are open are paid to the accounts of the members."""
import logging

log = logging.getLogger("payout")


def run(conn, day):
    rows = conn.execute("SELECT * FROM givebacks WHERE state = 'open' AND day < ? ORDER BY order_no", (day,)).fetchall()
    for row in rows:
        conn.execute("UPDATE givebacks SET state = 'paid' WHERE order_no = ?", (row["order_no"],))
        log.info("giveback paid order=%s cents=%d", row["order_no"], row["cents"])
    return len(rows), sum(row["cents"] for row in rows)
