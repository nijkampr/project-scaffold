"""The list of orders and the status history of one order.

Neither shows amounts: `order show` does that.
"""
from .. import audit
from ..errors import require
from . import create

STATUSES = ("draft", "confirmed", "cancelled")

_STATUS_ACTIONS = ("create", "copy", "confirm", "cancel")


def rows(conn, customer_id=None, status=None):
    """Orders by number, narrowed to a customer or a status when given."""
    require(status is None or status in STATUSES,
            "a status is one of %s" % ", ".join(STATUSES))
    sql = """SELECT o.id, o.status, o.date, o.customer_id, c.name AS customer, o.reference
             FROM orders o JOIN customers c ON c.id = o.customer_id"""
    wanted, args = [], []
    if customer_id is not None:
        wanted.append("o.customer_id = ?")
        args.append(customer_id)
    if status is not None:
        wanted.append("o.status = ?")
        args.append(status)
    if wanted:
        sql += " WHERE " + " AND ".join(wanted)
    return [dict(row) for row in conn.execute(sql + " ORDER BY o.id", args)]


def render(items):
    """The text of `order list`."""
    if not items:
        return "No orders."
    text = []
    for row in items:
        line = "order %d  %s  %s  %s (%d)" % (
            row["id"], row["status"], row["date"], row["customer"], row["customer_id"])
        if row["reference"]:
            line += "  ref %s" % row["reference"]
        text.append(line)
    return "\n".join(text)


def history(conn, order_id):
    """The status changes of an order, from its audit trail, oldest first."""
    create.get(conn, order_id)
    result = []
    for entry in audit.entries(conn, order_id):
        if entry["action"] not in _STATUS_ACTIONS:
            continue
        fields = entry["fields"]
        day = fields.get("confirm_date") if entry["action"] == "confirm" else fields.get("date")
        result.append({"seq": entry["seq"], "status": fields["status"], "date": day})
    return result


def render_history(items):
    """The text of `order history`; a change without a date shows `-`."""
    if not items:
        return "No history."
    return "\n".join(
        "%s  %s  (entry %d)" % (row["status"], row["date"] or "-", row["seq"])
        for row in items)
