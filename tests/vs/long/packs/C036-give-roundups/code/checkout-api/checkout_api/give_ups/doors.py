"""What the drivers take off at the door."""
import logging

log = logging.getLogger("doors")


def correct(conn, message):
    """The new total of a delivery. message: order, total_cents, at."""
    gift = conn.execute("SELECT * FROM gifts WHERE order_no = ?", (message["order"],)).fetchone()
    if gift is None or gift["state"] != "ok":
        return
    cents = -message["total_cents"] % 100
    with conn:
        conn.execute("UPDATE gifts SET door_cents = ?, cents = ? WHERE order_no = ?",
                     (message["total_cents"], cents, message["order"]))
    log.info("door total order=%s total=%d gift=%d", message["order"], message["total_cents"], cents)
