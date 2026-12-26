"""The free thing that goes with a code."""
import logging

log = logging.getLogger("give")


def ask(conn, order_no, code, at):
    """Returns the sku that goes in the order for nothing, or None."""
    with conn:
        row = conn.execute("SELECT * FROM codes WHERE code = ?", (code,)).fetchone()
        gift = row["sku"] if row is not None and row["state"] == "open" else None
        if gift:
            conn.execute("UPDATE codes SET state = 'used', order_no = ? WHERE code = ?", (order_no, code))
        conn.execute("INSERT OR REPLACE INTO orders VALUES (?, ?, ?, ?)", (order_no, code, gift, at))
    log.info("gift %s order=%s code=%s", "given" if gift else "refused", order_no, code)
    return gift
