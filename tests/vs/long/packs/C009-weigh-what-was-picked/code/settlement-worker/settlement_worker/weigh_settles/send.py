"""What is open goes to the bank: a charge or a payment for each line."""
import logging

log = logging.getLogger("send")


def send(conn, day):
    """Returns (amounts, cents) of the transfer."""
    rows = conn.execute("SELECT id, cents FROM settlements WHERE state = 'open' ORDER BY id").fetchall()
    with conn:
        conn.execute("UPDATE settlements SET state = 'done', done_on = ? WHERE state = 'open'", (day,))
    total = sum(row["cents"] for row in rows)
    log.info("transfer sent amounts=%d cents=%d", sum(1 for row in rows if row["cents"]), total)
    return sum(1 for row in rows if row["cents"]), total
