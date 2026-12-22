"""Suppliers and their invoices as text for the command line."""
from ..catalog import products
from ..errors import ShopError
from ..money import SHOP_CURRENCY, format_amount, parse_amount
from . import invoices, receipts, suppliers


def parse_line(text):
    """Read "SKU:QTY:PRICE" as (sku, quantity, unit price in cents)."""
    parts = text.split(":")
    if len(parts) != 3 or not parts[1].isdigit():
        raise ShopError("a line is SKU:QTY:PRICE, not %r" % text)
    return parts[0], int(parts[1]), parse_amount(parts[2])


def render_suppliers(items):
    if not items:
        return "No suppliers."
    text = []
    for row in items:
        line = "%d  %s  %s" % (row["id"], row["name"], row["currency"])
        if row["email"]:
            line += "  %s" % row["email"]
        text.append(line)
    return "\n".join(text)


def received_on(conn, invoice_id):
    """The day the goods came in, or None."""
    row = conn.execute(
        "SELECT date FROM receipts WHERE invoice_id = ?", (invoice_id,)).fetchone()
    return None if row is None else row["date"]


def render_invoice(conn, invoice_id):
    """The lines and totals of one supplier invoice."""
    invoice = invoices.get(conn, invoice_id)
    supplier = suppliers.get(conn, invoice["supplier_id"])
    code = invoice["currency"]
    text = ["Purchase invoice %d: %s %s of %s" % (
        invoice_id, supplier["name"], invoice["number"], invoice["date"])]
    for line in invoices.lines_of(conn, invoice_id):
        product = products.get_by_id(conn, line["product_id"])
        text.append("%d  %s  %d x %s  %s" % (
            line["line_no"], product["sku"], line["qty"],
            format_amount(line["unit_cents"], code),
            format_amount(line["qty"] * line["unit_cents"], code)))
    totals = invoices.totals(conn, invoice_id)
    text.append("Total: %s" % format_amount(totals["orig_cents"], code))
    if code != SHOP_CURRENCY:
        text.append("In EUR: %s" % format_amount(totals["shop_cents"]))
    day = received_on(conn, invoice_id)
    text.append("Received: %s" % (day or "not yet"))
    return "\n".join(text)


def render_list(conn, outstanding=False):
    """One line per invoice, or per invoice whose goods have not arrived."""
    rows = invoices.all_invoices(conn)
    if outstanding:
        waiting = set(receipts.outstanding(conn))
        rows = [row for row in rows if row["id"] in waiting]
    if not rows:
        return "No invoices."
    text = []
    for row in rows:
        totals = invoices.totals(conn, row["id"])
        text.append("%d  %s  %s  %s  %s" % (
            row["id"], row["date"], suppliers.get(conn, row["supplier_id"])["name"],
            row["number"], format_amount(totals["orig_cents"], row["currency"])))
    return "\n".join(text)


def render_supplier(conn, supplier_id):
    """One supplier with the products bought from it and what is on the way."""
    row = suppliers.get(conn, supplier_id)
    text = ["Supplier %d: %s" % (row["id"], row["name"]),
            "Invoices in: %s" % row["currency"]]
    if row["email"]:
        text.append("Email: %s" % row["email"])
    supplies = [item["sku"] for item in products.all_products(conn)
                if item["supplier_id"] == supplier_id]
    if supplies:
        text.append("Supplies: %s" % ", ".join(supplies))
    waiting = set(receipts.outstanding(conn))
    numbers = [invoice["number"] for invoice in invoices.all_invoices(conn)
               if invoice["supplier_id"] == supplier_id and invoice["id"] in waiting]
    if numbers:
        text.append("Goods awaited: %s" % ", ".join(numbers))
    return "\n".join(text)


def render_receipts(conn):
    """Every receipt with the invoice it belongs to and the number of units."""
    rows = receipts.all_receipts(conn)
    if not rows:
        return "No receipts."
    text = []
    for row in rows:
        units = sum(line["qty"] for line in invoices.lines_of(conn, row["invoice_id"]))
        number = invoices.get(conn, row["invoice_id"])["number"]
        text.append("receipt %d  %s  invoice %d  %s  %d units" % (
            row["id"], row["date"], row["invoice_id"], number, units))
    return "\n".join(text)
