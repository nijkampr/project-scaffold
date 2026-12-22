"""The journal for the accountant.

Each document gives a few rows that add up to zero: a debit is positive and a
credit negative. Amounts are cents in EUR.
"""
import csv

from ..documents import layout
from ..money import SHOP_CURRENCY
from ..orders import totals
from ..purchasing import invoices

COLUMNS = ("date", "doc", "account", "amount", "orig_currency", "orig_amount")


def _row(date, doc, account, amount, currency=SHOP_CURRENCY, orig_amount=None):
    foreign = currency != SHOP_CURRENCY
    return {
        "date": date,
        "doc": doc,
        "account": account,
        "amount": amount,
        "orig_currency": currency if foreign else "",
        "orig_amount": orig_amount if foreign else "",
    }


def _sales(conn):
    orders = conn.execute(
        "SELECT id, confirm_date FROM orders WHERE status = 'confirmed' ORDER BY id").fetchall()
    for order in orders:
        lines = totals.order_lines(conn, order["id"])
        goods = totals.add_up([line for line in lines if line["kind"] == "goods"])
        shipping = totals.add_up([line for line in lines if line["kind"] == "shipping"])
        date, doc = order["confirm_date"], layout.invoice_number(order["id"])
        yield _row(date, doc, "receivable", goods["gross_cents"] + shipping["gross_cents"])
        yield _row(date, doc, "sales", -goods["net_cents"])
        yield _row(date, doc, "shipping", -shipping["net_cents"])
        yield _row(date, doc, "vat", -(goods["vat_cents"] + shipping["vat_cents"]))


def _payments(conn):
    for payment in conn.execute("SELECT id, date, amount_cents FROM payments ORDER BY id"):
        doc = "PAY-%06d" % payment["id"]
        yield _row(payment["date"], doc, "bank", payment["amount_cents"])
        yield _row(payment["date"], doc, "receivable", -payment["amount_cents"])


def _credit_notes(conn):
    notes = conn.execute(
        """SELECT r.id, r.date, SUM(l.net_cents) AS net, SUM(l.vat_cents) AS vat
           FROM returns r JOIN return_lines l ON l.return_id = r.id
           GROUP BY r.id, r.date ORDER BY r.id""").fetchall()
    for note in notes:
        doc = layout.credit_note_number(note["id"])
        yield _row(note["date"], doc, "returns", note["net"])
        yield _row(note["date"], doc, "vat", note["vat"])
        yield _row(note["date"], doc, "receivable", -(note["net"] + note["vat"]))


def _purchases(conn):
    for invoice in invoices.all_invoices(conn):
        total = invoices.totals(conn, invoice["id"])
        date, doc = invoice["date"], "PI-%06d" % invoice["id"]
        yield _row(date, doc, "purchases", total["shop_cents"],
                   total["currency"], total["orig_cents"])
        yield _row(date, doc, "payable", -total["shop_cents"],
                   total["currency"], -total["orig_cents"])


def rows(conn):
    """The journal by date. Rows of nothing are left out."""
    collected = []
    for source in (_sales, _payments, _credit_notes, _purchases):
        collected.extend(row for row in source(conn) if row["amount"] != 0)
    collected.sort(key=lambda row: row["date"])  # stable: keeps documents together
    return collected


def write(conn, path):
    """Write the journal as CSV and return the number of rows."""
    collected = rows(conn)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(collected)
    return len(collected)
