"""The journal for the accountant.

Each document gives a few rows that add up to zero: a debit is positive and a
credit negative. Amounts are cents in EUR; a document in another currency also
carries the amount in that currency.
"""
import csv

from .. import fx
from ..documents import layout
from ..money import SHOP_CURRENCY
from ..orders import totals
from ..purchasing import invoices
from ..returns import values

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
        """SELECT id, confirm_date, currency, fx_ppm FROM orders
           WHERE status = 'confirmed' ORDER BY id""").fetchall()
    for order in orders:
        lines = totals.order_lines(conn, order["id"])
        goods_lines = [line for line in lines if line["kind"] == "goods"]
        shipping_lines = [line for line in lines if line["kind"] == "shipping"]
        goods = totals.add_up_shop(goods_lines, order["fx_ppm"])
        shipping = totals.add_up_shop(shipping_lines, order["fx_ppm"])
        own_goods, own_shipping = totals.add_up(goods_lines), totals.add_up(shipping_lines)
        date, doc = order["confirm_date"], layout.invoice_number(order["id"])
        code = order["currency"]
        yield _row(date, doc, "receivable", goods["gross_cents"] + shipping["gross_cents"],
                   code, own_goods["gross_cents"] + own_shipping["gross_cents"])
        yield _row(date, doc, "sales", -goods["net_cents"], code, -own_goods["net_cents"])
        yield _row(date, doc, "shipping", -shipping["net_cents"],
                   code, -own_shipping["net_cents"])
        yield _row(date, doc, "vat", -(goods["vat_cents"] + shipping["vat_cents"]),
                   code, -(own_goods["vat_cents"] + own_shipping["vat_cents"]))


def _payments(conn):
    rows = conn.execute(
        """SELECT p.id, p.date, p.amount_cents, o.currency, o.fx_ppm
           FROM payments p JOIN orders o ON o.id = p.order_id ORDER BY p.id""")
    for payment in rows:
        doc = "PAY-%06d" % payment["id"]
        code, own = payment["currency"], payment["amount_cents"]
        amount = fx.to_shop(own, payment["fx_ppm"])
        yield _row(payment["date"], doc, "bank", amount, code, own)
        yield _row(payment["date"], doc, "receivable", -amount, code, -own)


def _credit_notes(conn):
    notes = {}
    for line in values.lines(conn):
        notes.setdefault(line["return_id"], []).append(line)
    for return_id in sorted(notes):
        lines = notes[return_id]
        date, doc = lines[0]["date"], layout.credit_note_number(return_id)
        code = lines[0]["currency"]
        net = sum(line["shop_net_cents"] for line in lines)
        vat = sum(line["shop_vat_cents"] for line in lines)
        own_net = sum(line["net_cents"] for line in lines)
        own_vat = sum(line["vat_cents"] for line in lines)
        yield _row(date, doc, "returns", net, code, own_net)
        yield _row(date, doc, "vat", vat, code, own_vat)
        yield _row(date, doc, "receivable", -(net + vat), code, -(own_net + own_vat))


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
        collected.extend(row for row in source(conn) if row["amount"] or row["orig_amount"])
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
