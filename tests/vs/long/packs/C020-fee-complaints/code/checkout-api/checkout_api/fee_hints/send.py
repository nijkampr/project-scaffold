"""The mail of the afternoon: who is a few euro short of a free delivery."""
import logging

log = logging.getLogger("hints")
NEAR = 500


def run(conn, day, free_from):
    """One mail per order, about the basket as it was when the customer ordered. Returns the orders."""
    sent = []
    if not free_from:
        return sent
    with conn:
        rows = conn.execute("SELECT * FROM baskets WHERE day > ? AND kind != 'hour' AND order_no NOT IN "
                            "(SELECT order_no FROM hints) ORDER BY order_no", (day,)).fetchall()
        for row in rows:
            short = free_from - (row["goods"] - row["off"])
            if 0 < short <= NEAR:
                conn.execute("INSERT INTO hints VALUES (?, ?, ?)", (row["order_no"], short, day))
                log.info("hint sent order=%s short=%d", row["order_no"], short)
                sent.append(row["order_no"])
    return sent
