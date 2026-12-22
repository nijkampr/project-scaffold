"""Changes to a draft beyond adding lines and setting discounts.

Every change writes its audit entry.
"""
from .. import audit
from ..db.connect import transaction
from ..errors import NotFound, require
from . import create, lines

MAX_REFERENCE = 40


def set_reference(conn, order_id, reference):
    """Store the customer's own order number. An empty text removes it."""
    create.get_draft(conn, order_id)
    text = (reference or "").strip()
    require(len(text) <= MAX_REFERENCE,
            "a reference is at most %d characters" % MAX_REFERENCE)
    value = text or None
    with transaction(conn):
        conn.execute("UPDATE orders SET reference = ? WHERE id = ?", (value, order_id))
        audit.write(conn, order_id, "set-reference", reference=value)


def _line(conn, order_id, line_no):
    row = conn.execute(
        """SELECT id, product_id, qty FROM order_lines
           WHERE order_id = ? AND line_no = ?""", (order_id, line_no)).fetchone()
    if row is None:
        raise NotFound("no line %s on order %s" % (line_no, order_id))
    return row


def set_qty(conn, order_id, line_no, qty):
    """Change the number of units on one line of a draft."""
    create.get_draft(conn, order_id)
    require(0 < qty <= lines.MAX_QTY, "quantity must be from 1 to %d" % lines.MAX_QTY)
    line = _line(conn, order_id, line_no)
    with transaction(conn):
        conn.execute("UPDATE order_lines SET qty = ? WHERE id = ?", (qty, line["id"]))
        audit.write(conn, order_id, "set-qty", line=line_no, qty=qty)


def remove_line(conn, order_id, line_no):
    """Take a line off a draft. The lines after it move up one number."""
    create.get_draft(conn, order_id)
    line = _line(conn, order_id, line_no)
    with transaction(conn):
        conn.execute("DELETE FROM order_lines WHERE id = ?", (line["id"],))
        later = conn.execute(
            """SELECT id, line_no FROM order_lines WHERE order_id = ? AND line_no > ?
               ORDER BY line_no""", (order_id, line_no)).fetchall()
        for row in later:
            conn.execute("UPDATE order_lines SET line_no = ? WHERE id = ?",
                         (row["line_no"] - 1, row["id"]))
        audit.write(conn, order_id, "remove-line", line=line_no,
                    product_id=line["product_id"], qty=line["qty"], renumbered=len(later))
