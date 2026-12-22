"""The journal for the accountant.

Each document gives a few rows that add up to zero: a debit is positive and a
credit negative. Amounts are cents in EUR.
"""
import csv

from .. import fx
from ..documents import layout
from ..money import SHOP_CURRENCY
from ..orders import totals
from ..returns import shop_values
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


def _document_rows(date, doc, currency, parts):
    """Rows for (account, EUR cents, cents in the currency of the document)."""
    for account, amount, orig in parts:
        yield _row(date, doc, account, amount, currency, orig)


def _sales(conn):
    orders = conn.execute(
        """SELECT id, confirm_date, currency FROM orders
           WHERE status = 'confirmed' ORDER BY id""").fetchall()
    for order in orders:
        lines = totals.order_lines(conn, order["id"])
        kinds = [[line for line in lines if line["kind"] == kind] for kind in ("goods", "shipping")]
        goods, shipping = (totals.add_up_shop(part) for part in kinds)
        own_goods, own_shipping = (totals.add_up(part) for part in kinds)
        date, doc = order["confirm_date"], layout.invoice_number(order["id"])
        yield from _document_rows(date, doc, order["currency"], (
            ("receivable", goods["gross_cents"] + shipping["gross_cents"],
             own_goods["gross_cents"] + own_shipping["gross_cents"]),
            ("sales", -goods["net_cents"], -own_goods["net_cents"]),
            ("shipping", -shipping["net_cents"], -own_shipping["net_cents"]),
            ("vat", -(goods["vat_cents"] + shipping["vat_cents"]),
             -(own_goods["vat_cents"] + own_shipping["vat_cents"])),
        ))


def _payments(conn):
    payments = conn.execute(
        """SELECT p.id, p.date, p.amount_cents, o.currency, o.fx_ppm
           FROM payments p JOIN orders o ON o.id = p.order_id ORDER BY p.id""")
    for payment in payments:
        own = payment["amount_cents"]
        amount = fx.to_shop(own, payment["fx_ppm"])
        yield from _document_rows(payment["date"], "PAY-%06d" % payment["id"], payment["currency"],
                                  (("bank", amount, own), ("receivable", -amount, -own)))


def _credit_notes(conn):
    notes = conn.execute(
        """SELECT r.id, r.date, o.currency, o.fx_ppm
           FROM returns r JOIN orders o ON o.id = r.order_id ORDER BY r.id""").fetchall()
    for note in notes:
        lines = conn.execute(
            "SELECT id, net_cents, vat_cents FROM return_lines WHERE return_id = ? ORDER BY id",
            (note["id"],)).fetchall()
        converted = [shop_values.of(conn, line["id"], note["fx_ppm"]) for line in lines]
        net = sum(item["net_cents"] for item in converted)
        vat = sum(item["vat_cents"] for item in converted)
        own_net = sum(line["net_cents"] for line in lines)
        own_vat = sum(line["vat_cents"] for line in lines)
        yield from _document_rows(
            note["date"], layout.credit_note_number(note["id"]), note["currency"],
            (("returns", net, own_net), ("vat", vat, own_vat),
             ("receivable", -(net + vat), -(own_net + own_vat))))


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
