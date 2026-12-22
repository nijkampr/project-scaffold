"""Copying an order, the way a customer reorders.

A copy is a new draft. It keeps what was chosen on the original, the currency
too; prices, the exchange rate and VAT rates are those of today's catalog and
configuration.
"""
from .. import audit, dates, fx
from ..catalog import products
from ..customers import customers
from ..db.connect import insert, transaction
from ..errors import require
from . import create, lines, totals


def copy_order(conn, cfg, order_id, date):
    """Make a draft with the goods of an earlier order and return its id."""
    source = create.get(conn, order_id)
    customers.require_not_blocked(conn, source["customer_id"])
    dates.check(date)
    goods = [line for line in totals.order_lines(conn, order_id) if line["kind"] == "goods"]
    require(goods, "order %d has no lines to copy" % order_id)
    for line in goods:
        products.require_sold(products.get_by_id(conn, line["product_id"]))
    code = source["currency"]
    ppm = fx.offered_ppm(cfg, code)
    with transaction(conn):
        new_id = insert(conn, "orders", {
            "customer_id": source["customer_id"],
            "address_id": source["address_id"],
            "status": "draft",
            "date": date,
            "copied_from": order_id,
            "reference": source["reference"],
            "currency": code,
            "fx_ppm": ppm,
        })
        audit.write(conn, new_id, "copy", copied_from=order_id,
                    customer_id=source["customer_id"], date=date, status="draft",
                    address_id=source["address_id"], reference=source["reference"],
                    currency=code, fx_ppm=ppm)
        for line in goods:
            product = products.get_by_id(conn, line["product_id"])
            lines.insert_line(conn, new_id, product["id"], product["name"], line["qty"],
                              fx.from_shop(product["price_cents"], ppm), cfg.vat_bp,
                              discount_bp=line["discount_bp"])
    return new_id
