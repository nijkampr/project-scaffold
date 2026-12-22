"""Credit notes as data, and what is owed back to customers."""
from ..errors import found
from ..payments import allocation


def credit_note(conn, return_id):
    """The return, its lines and the totals of its credit note."""
    row = conn.execute(
        "SELECT id, order_id, date, reason FROM returns WHERE id = ?", (return_id,)).fetchone()
    note = dict(found(row, "return", return_id))
    rows = conn.execute(
        """SELECT l.line_no, l.qty, l.net_cents, l.vat_cents, o.description, o.vat_bp, p.sku
           FROM return_lines l
           JOIN returns r ON r.id = l.return_id
           JOIN order_lines o ON o.order_id = r.order_id AND o.line_no = l.line_no
           JOIN products p ON p.id = o.product_id
           WHERE l.return_id = ? ORDER BY l.id""", (return_id,)).fetchall()
    note["lines"] = [dict(line) for line in rows]
    note["net_cents"] = sum(line["net_cents"] for line in rows)
    note["vat_cents"] = sum(line["vat_cents"] for line in rows)
    note["gross_cents"] = note["net_cents"] + note["vat_cents"]
    return note


def all_returns(conn):
    """Every return with its totals, by number."""
    rows = conn.execute("SELECT id FROM returns ORDER BY id").fetchall()
    return [credit_note(conn, row["id"]) for row in rows]


def refunds_due(conn):
    """Orders for which money has to be paid back."""
    return [
        {"order_id": item["order_id"], "customer_id": item["customer_id"],
         "refund_cents": item["refund_cents"], "currency": item["currency"]}
        for item in allocation.balances(conn) if item["refund_cents"] > 0
    ]
