"""What a code takes off an order. The app asks as the customer types it."""
import logging

log = logging.getLogger("take")


def ask(conn, order_no, code, goods, at, delivery_day, minimum):
    """goods: cents of the goods, the deals taken off. Returns the cents the code takes off."""
    with conn:
        row = conn.execute("SELECT * FROM vouchers WHERE code = ?", (code,)).fetchone()
        why = None
        if row is None:
            why = "unknown"
        elif row["state"] != "open":
            why = "spent"
        elif goods < minimum:
            why = "under"
        cents = 0 if why else row["cents"]
        conn.execute("INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?, ?, 'open', ?)",
                     (order_no, code, goods, cents, at, delivery_day))
    if why:
        log.info("code refused order=%s code=%s goods=%d reason=%s", order_no, code, goods, why)
    else:
        log.info("code taken order=%s code=%s goods=%d cents=%d", order_no, code, goods, cents)
    return cents


def charge(conn, day):
    """The orders delivered on that day or before are paid: their codes are spent. Returns the order numbers."""
    rows = conn.execute("SELECT * FROM orders WHERE state = 'open' AND delivery_day <= ? ORDER BY order_no", (day,)).fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE orders SET state = 'charged' WHERE order_no = ?", (row["order_no"],))
            if row["cents"]:
                conn.execute("UPDATE vouchers SET state = 'used', order_no = ?, used_at = ? WHERE code = ?",
                             (row["order_no"], row["asked_at"], row["code"]))
    return [row["order_no"] for row in rows]
