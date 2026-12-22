"""Checks that the records agree with each other.

Nothing is changed. Every problem found is one line of text.
"""
from ..payments import allocation
from ..reports import daily
from . import rebuild


def _summary(conn):
    stored = {
        row["day"]: (row["orders"], row["net_cents"], row["vat_cents"], row["gross_cents"])
        for row in daily.rows(conn)
    }
    wanted = rebuild.compute(conn)
    days = sorted(set(stored) | set(wanted))
    return ["daily_sales of %s does not match the orders" % day
            for day in days if stored.get(day) != wanted.get(day)]


def _payments(conn):
    problems = []
    for row in allocation.balances(conn):
        if row["paid_cents"] > row["gross_cents"]:
            problems.append("order %d is paid more than its total" % row["order_id"])
    return problems


def _returns(conn):
    rows = conn.execute(
        """SELECT o.order_id, o.line_no FROM order_lines o
           JOIN returns r ON r.order_id = o.order_id
           JOIN return_lines l ON l.return_id = r.id AND l.line_no = o.line_no
           GROUP BY o.order_id, o.line_no, o.qty
           HAVING SUM(l.qty) > o.qty
           ORDER BY o.order_id, o.line_no""").fetchall()
    return ["order %d line %d has more returned than sold" % (row["order_id"], row["line_no"])
            for row in rows]


def _unconfirmed(conn):
    rows = conn.execute(
        """SELECT DISTINCT o.id FROM orders o JOIN payments p ON p.order_id = o.id
           WHERE o.status <> 'confirmed' ORDER BY o.id""").fetchall()
    return ["order %d has payments but is not confirmed" % row["id"] for row in rows]


def _numbering(conn):
    rows = conn.execute(
        """SELECT order_id FROM order_lines GROUP BY order_id
           HAVING MIN(line_no) <> 1 OR MAX(line_no) <> COUNT(*)
           ORDER BY order_id""").fetchall()
    return ["order %d has a gap in its line numbers" % row["order_id"] for row in rows]


def _dates(conn):
    rows = conn.execute(
        """SELECT id FROM orders
           WHERE status = 'confirmed' AND (confirm_date IS NULL OR due_date IS NULL
                                           OR confirm_date < date OR due_date < confirm_date)
           ORDER BY id""").fetchall()
    return ["order %d is confirmed with missing or wrong dates" % row["id"] for row in rows]


def _stock(conn):
    """Goods sold, cancelled and restocked have to show in the movements."""
    rows = conn.execute(
        """SELECT o.id,
                  (SELECT COALESCE(SUM(l.qty), 0) FROM order_lines l
                   WHERE l.order_id = o.id AND l.kind = 'goods') AS wanted,
                  (SELECT COALESCE(SUM(m.qty), 0) FROM stock_movements m
                   WHERE m.ref = o.id AND m.reason IN ('sale', 'cancel')) AS booked
           FROM orders o ORDER BY o.id""").fetchall()
    status = {row["id"]: row["status"]
              for row in conn.execute("SELECT id, status FROM orders ORDER BY id")}
    return ["order %d: the stock movements do not match the lines" % row["id"]
            for row in rows
            if -row["booked"] != (row["wanted"] if status[row["id"]] == "confirmed" else 0)]


def _restocked(conn):
    rows = conn.execute(
        """SELECT r.id, r.restock,
                  (SELECT COALESCE(SUM(l.qty), 0) FROM return_lines l
                   WHERE l.return_id = r.id) AS qty,
                  (SELECT COALESCE(SUM(m.qty), 0) FROM stock_movements m
                   WHERE m.ref = r.id AND m.reason = 'return') AS booked
           FROM returns r ORDER BY r.id""").fetchall()
    return ["return %d: the stock movements do not match" % row["id"]
            for row in rows if row["booked"] != (row["qty"] if row["restock"] else 0)]


def _received(conn):
    rows = conn.execute(
        """SELECT r.id,
                  (SELECT COALESCE(SUM(l.qty), 0) FROM purchase_lines l
                   WHERE l.invoice_id = r.invoice_id) AS qty,
                  (SELECT COALESCE(SUM(m.qty), 0) FROM stock_movements m
                   WHERE m.ref = r.id AND m.reason = 'receipt') AS booked
           FROM receipts r ORDER BY r.id""").fetchall()
    return ["receipt %d: the stock movements do not match the invoice" % row["id"]
            for row in rows if row["qty"] != row["booked"]]


def _purchases(conn):
    rows = conn.execute(
        """SELECT i.id FROM purchase_invoices i
           LEFT JOIN purchase_lines l ON l.invoice_id = i.id
           WHERE l.id IS NULL ORDER BY i.id""").fetchall()
    return ["purchase invoice %d has no lines" % row["id"] for row in rows]


def _prices(conn):
    rows = conn.execute(
        """SELECT p.sku FROM products p
           WHERE p.price_cents IS NOT
                 (SELECT h.price_cents FROM price_history h
                  WHERE h.product_id = p.id ORDER BY h.id DESC LIMIT 1)
           ORDER BY p.sku""").fetchall()
    return ["product %s: the price is not the last one in its history" % row["sku"]
            for row in rows]


def _audited(conn):
    rows = conn.execute(
        """SELECT o.id FROM orders o
           WHERE NOT EXISTS (SELECT 1 FROM audit a WHERE a.order_id = o.id)
           ORDER BY o.id""").fetchall()
    return ["order %d has no audit entry" % row["id"] for row in rows]


def verify(conn):
    """The list of problems, empty when the books are consistent."""
    return (_summary(conn) + _payments(conn) + _returns(conn) + _unconfirmed(conn)
            + _numbering(conn) + _dates(conn) + _stock(conn) + _restocked(conn)
            + _received(conn) + _purchases(conn) + _prices(conn) + _audited(conn))
