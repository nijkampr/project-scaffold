"""Choosing the currency of a draft."""
from .. import audit, fx
from ..catalog import products
from ..db.connect import transaction
from . import create, totals


def set_currency(conn, cfg, order_id, code):
    """Put a draft into a currency at the rate of now.

    Every goods line is priced again from the current product price; quantity,
    discount and VAT rate stay.
    """
    create.get_draft(conn, order_id)
    ppm = fx.offered_ppm(cfg, code)
    with transaction(conn):
        conn.execute(
            "UPDATE orders SET currency = ?, fx_ppm = ? WHERE id = ?", (code, ppm, order_id))
        audit.write(conn, order_id, "set-currency", currency=code, fx_ppm=ppm)
        for line in totals.order_lines(conn, order_id):
            if line["kind"] != "goods":
                continue
            price = products.get_by_id(conn, line["product_id"])["price_cents"]
            unit = fx.from_shop(price, ppm)
            conn.execute("UPDATE order_lines SET unit_cents = ? WHERE id = ?", (unit, line["id"]))
            audit.write(conn, order_id, "set-currency", line=line["line_no"], unit_cents=unit,
                        currency=code)
