"""Invoices from suppliers.

An invoice may be in another currency than EUR. The rate of the day it is
entered is stored with it, and its EUR value is worked out line by line.
"""
from .. import dates, fx
from ..catalog import products
from ..db.connect import insert, transaction
from ..errors import found, require
from . import suppliers

_COLUMNS = "id, supplier_id, number, date, currency, fx_ppm"


def record(conn, cfg, supplier_id, number, date, lines, currency=None):
    """Enter a supplier invoice and return its id.

    `lines` is a list of (sku, quantity, unit price in cents) in the currency
    of the invoice, which is the currency of the supplier when none is given.
    """
    supplier = suppliers.get(conn, supplier_id)
    dates.check(date)
    require((number or "").strip() != "", "an invoice needs the supplier's number")
    require(lines, "an invoice needs at least one line")
    code = currency or supplier["currency"]
    ppm = fx.rate_ppm(cfg, code)
    taken = conn.execute(
        "SELECT 1 FROM purchase_invoices WHERE supplier_id = ? AND number = ?",
        (supplier_id, number.strip())).fetchone()
    require(taken is None, "invoice %s of this supplier is already entered" % number)
    with transaction(conn):
        invoice_id = insert(conn, "purchase_invoices", {
            "supplier_id": supplier_id,
            "number": number.strip(),
            "date": date,
            "currency": code,
            "fx_ppm": ppm,
        })
        for line_no, (sku, qty, unit_cents) in enumerate(lines, start=1):
            require(qty > 0, "quantity must be above zero")
            require(unit_cents >= 0, "a price cannot be negative")
            insert(conn, "purchase_lines", {
                "invoice_id": invoice_id,
                "line_no": line_no,
                "product_id": products.get(conn, sku)["id"],
                "qty": qty,
                "unit_cents": unit_cents,
            })
    return invoice_id


def get(conn, invoice_id):
    row = conn.execute(
        "SELECT %s FROM purchase_invoices WHERE id = ?" % _COLUMNS, (invoice_id,)).fetchone()
    return found(row, "purchase invoice", invoice_id)


def lines_of(conn, invoice_id):
    return conn.execute(
        """SELECT id, invoice_id, line_no, product_id, qty, unit_cents
           FROM purchase_lines WHERE invoice_id = ? ORDER BY line_no""",
        (invoice_id,)).fetchall()


def totals(conn, invoice_id):
    """The total in the currency of the invoice and in EUR.

    The EUR total is the sum of the converted lines.
    """
    invoice = get(conn, invoice_id)
    own = 0
    shop = 0
    for line in lines_of(conn, invoice_id):
        amount = line["qty"] * line["unit_cents"]
        own += amount
        shop += fx.to_shop(amount, invoice["fx_ppm"])
    return {"currency": invoice["currency"], "orig_cents": own, "shop_cents": shop}


def all_invoices(conn):
    """Every purchase invoice, by date and then number of entry."""
    return conn.execute(
        "SELECT %s FROM purchase_invoices ORDER BY date, id" % _COLUMNS).fetchall()
