"""The audit trail of orders.

Every entry belongs to one order and has an action and the fields that were
set. Entries are numbered in the order they were written; nothing records
the clock. Entries are only ever added.
"""
import json

from .db.connect import insert


def write(conn, order_id, action, **fields):
    """Add an entry. The fields keep the order in which they are passed."""
    pairs = [[name, value] for name, value in fields.items()]
    return insert(conn, "audit", {
        "order_id": order_id,
        "action": action,
        "fields": json.dumps(pairs),
    })


def entries(conn, order_id):
    """The entries of one order, oldest first."""
    rows = conn.execute(
        "SELECT id, order_id, action, fields FROM audit WHERE order_id = ? ORDER BY id",
        (order_id,)).fetchall()
    return [
        {
            "seq": row["id"],
            "order_id": row["order_id"],
            "action": row["action"],
            "fields": dict(json.loads(row["fields"])),
        }
        for row in rows
    ]


def _value_text(value):
    if value is None:
        return "-"
    text = str(value)
    if text == "" or any(char.isspace() or char == '"' for char in text):
        return json.dumps(text)
    return text


def render(entry):
    """One line of text: the number, the action and name=value pairs."""
    parts = [str(entry["seq"]), entry["action"]]
    parts.extend(
        "%s=%s" % (name, _value_text(value)) for name, value in entry["fields"].items())
    return " ".join(parts)
