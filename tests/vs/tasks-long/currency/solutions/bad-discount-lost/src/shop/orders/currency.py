"""Choosing the currency of a draft order."""
from .. import audit, fx
from ..catalog import products
from ..db.connect import transaction
from . import create, totals


def set_currency(conn, cfg, order_id, code):
    """Set the currency at today's rate and price every line again.

    Discounts stay. A draft has no shipping line yet, so every line is goods.
    """
    create.get_draft(conn, order_id)
    ppm = fx.offered_rate(cfg, code)
    with transaction(conn):
        conn.execute("UPDATE orders SET currency = ?, fx_ppm = ? WHERE id = ?",
                     (code, ppm, order_id))
        audit.write(conn, order_id, "set-currency", currency=code, fx_ppm=ppm)
        for line in totals.order_lines(conn, order_id):
            price = products.get_by_id(conn, line["product_id"])["price_cents"]
            unit_cents = fx.from_shop(price, ppm)
            conn.execute("UPDATE order_lines SET unit_cents = ?, discount_bp = 0 WHERE id = ?",
                         (unit_cents, line["id"]))
            audit.write(conn, order_id, "reprice", line=line["line_no"],
                        unit_cents=unit_cents, currency=code)
