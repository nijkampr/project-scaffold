"""Discount codes. A code is used at most as often as it allows."""
import logging

from checkout_api import money

log = logging.getLogger("coupons")

SCHEMA = """
CREATE TABLE IF NOT EXISTS coupons (code TEXT PRIMARY KEY, kind TEXT, value INTEGER, uses_left INTEGER, expires INTEGER);
CREATE TABLE IF NOT EXISTS coupon_uses (code TEXT, order_id TEXT, PRIMARY KEY (code, order_id));
"""


#+ 2025-06-03 coupons: fixed and percentage discounts
def discount(kind, value, total_minor):
    if kind == "fixed":
        return min(value, total_minor)
    if kind == "percent":
        return money.percent(total_minor, value)
    raise ValueError("unknown kind %s" % kind)
#-

#+ 2025-06-10 coupons: store codes and their remaining uses
def add(conn, code, kind, value, uses, expires):
    conn.execute("INSERT INTO coupons VALUES (?, ?, ?, ?, ?)", (code.upper(), kind, value, uses, expires))
#-

#+ 2025-07-29 coupons: an order uses a code once, also when the page is sent twice
def redeem(conn, code, order_id, total_minor, now):
    code = code.upper()
    row = conn.execute("SELECT * FROM coupons WHERE code = ?", (code,)).fetchone()
    if row is None or row["expires"] < now:
        log.info("coupon refused code=%s reason=%s", code, "unknown" if row is None else "expired")
        return 0
    used = conn.execute("SELECT 1 FROM coupon_uses WHERE code = ? AND order_id = ?", (code, order_id)).fetchone()
    if not used:
        if row["uses_left"] < 1:
            log.info("coupon refused code=%s reason=%s", code, "used up")
            return 0
        conn.execute("INSERT INTO coupon_uses VALUES (?, ?)", (code, order_id))
        conn.execute("UPDATE coupons SET uses_left = uses_left - 1 WHERE code = ?", (code,))
    return discount(row["kind"], row["value"], total_minor)
#-

#+ 2025-12-02 coupons: give a use back when the order fails
def release(conn, order_id):
    rows = conn.execute("SELECT code FROM coupon_uses WHERE order_id = ?", (order_id,)).fetchall()
    for row in rows:
        conn.execute("UPDATE coupons SET uses_left = uses_left + 1 WHERE code = ?", (row["code"],))
    conn.execute("DELETE FROM coupon_uses WHERE order_id = ?", (order_id,))
    return len(rows)
#-
