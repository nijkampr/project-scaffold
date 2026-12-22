"""The lines of a draft order.

A line keeps the price and the VAT rate of the moment it was made. Its price is
in the currency of the order. Lines are numbered from 1 within their order.
"""
from .. import audit, fx
from ..catalog import products
from ..db.connect import insert, transaction
from ..errors import require
from . import create

MAX_QTY = 1000000


def next_line_no(conn, order_id):
    row = conn.execute(
        "SELECT MAX(line_no) FROM order_lines WHERE order_id = ?", (order_id,)).fetchone()
    return (row[0] or 0) + 1


def insert_line(conn, order_id, product_id, description, qty, unit_cents, vat_bp,
                discount_bp=0, kind="goods"):
    """Store a line and write its audit entry. Returns the line number.

    `unit_cents` is in the currency of the order.
    """
    currency = create.get(conn, order_id)["currency"]
    line_no = next_line_no(conn, order_id)
    insert(conn, "order_lines", {
        "order_id": order_id,
        "line_no": line_no,
        "product_id": product_id,
        "description": description,
        "qty": qty,
        "unit_cents": unit_cents,
        "discount_bp": discount_bp,
        "vat_bp": vat_bp,
        "kind": kind,
    })
    audit.write(conn, order_id, "add-line", line=line_no, kind=kind, product_id=product_id,
                description=description, qty=qty, unit_cents=unit_cents,
                discount_bp=discount_bp, vat_bp=vat_bp, currency=currency)
    return line_no


def add_line(conn, cfg, order_id, sku, qty):
    """Put a product on a draft order at its current price, at the order's rate."""
    order = create.get_draft(conn, order_id)
    require(0 < qty <= MAX_QTY, "quantity must be from 1 to %d" % MAX_QTY)
    product = products.get(conn, sku)
    products.require_sold(product)
    with transaction(conn):
        return insert_line(conn, order_id, product["id"], product["name"], qty,
                           fx.from_shop(product["price_cents"], order["fx_ppm"]), cfg.vat_bp)
