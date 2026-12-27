"""The nightly run: the surcharge of the deliveries of the day after."""
import datetime as dt
import logging

log = logging.getLogger("charge")


def covered(conn, order):
    """Whether a pass of the member or of his household covers the order."""
    return conn.execute(
        "SELECT 1 FROM passes WHERE (holder = ? OR id IN (SELECT pass_id FROM household WHERE member = ?)) "
        "AND bought_at <= ? AND from_day <= ? AND until_day >= ?",
        (order["member"], order["member"], order["placed_at"], order["day"], order["day"])).fetchone() is not None


def run(conn, day, cents, first_day):
    """Charges the orders for delivery on day when it is a Saturday, from first_day on. Returns the orders."""
    if not first_day or day < first_day or dt.date.fromisoformat(day).weekday() != 5:
        return []
    made = []
    for order in conn.execute("SELECT * FROM orders WHERE day = ? AND state != 'cancelled' ORDER BY id", (day,)).fetchall():
        if not covered(conn, order) and not conn.execute(
                "SELECT 1 FROM surcharges WHERE order_no = ?", (order["id"],)).fetchone():
            conn.execute("INSERT INTO surcharges VALUES (?, ?, ?)", (order["id"], cents, day))
            log.info("surcharge made order=%s cents=%d day=%s", order["id"], cents, day)
            made.append(order["id"])
    return made
