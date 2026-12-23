"""Orders at suppliers: made, filled with lines, sent, and received in one or more deliveries."""
from toolhire.errors import HireError
from toolhire.rules import checks, dates
from toolhire.store import audit, parts, suppliers


def new(conn, supplier_id, day):
    supplier = suppliers.get(conn, supplier_id)
    if not supplier["active"]:
        raise HireError("supplier %s is no longer used" % supplier["name"])
    order = conn.execute("INSERT INTO purchase_orders (supplier_id, made, state) VALUES (?, ?, 'open')",
                         (supplier_id, day.isoformat())).lastrowid
    audit.record(conn, "purchase", order, "create", supplier=supplier_id)
    return order


def get(conn, order_id):
    row = conn.execute("SELECT o.*, s.name AS supplier_name, s.lead_days AS lead_days FROM purchase_orders o "
                       "JOIN suppliers s ON s.id = o.supplier_id WHERE o.id = ?", (order_id,)).fetchone()
    if row is None:
        raise HireError("no purchase order %s" % order_id)
    return row


def lines(conn, order_id):
    return conn.execute("SELECT l.*, p.code AS code, p.name AS part_name FROM purchase_lines l "
                        "JOIN parts p ON p.id = l.part_id WHERE l.order_id = ? ORDER BY l.id", (order_id,)).fetchall()


def add_line(conn, order_id, code, count):
    """The price is the cost of the part at this moment."""
    order = get(conn, order_id)
    if order["state"] != "open":
        raise HireError("order %s is already %s" % (order_id, order["state"]))
    part = parts.get(conn, code)
    if part["supplier_id"] != order["supplier_id"]:
        raise HireError("part %s comes from %s" % (part["code"], part["supplier_name"]))
    checks.positive(count, "the count")
    conn.execute("INSERT INTO purchase_lines (order_id, part_id, count, cost_cents) VALUES (?, ?, ?, ?)",
                 (order_id, part["id"], count, part["cost_cents"]))
    audit.record(conn, "purchase", order_id, "line", part=part["code"], count=count)


def total(conn, order_id):
    return sum(line["count"] * line["cost_cents"] for line in lines(conn, order_id))


def send(conn, order_id, day):
    order = get(conn, order_id)
    if order["state"] != "open":
        raise HireError("order %s is already %s" % (order_id, order["state"]))
    if not lines(conn, order_id):
        raise HireError("order %s has no lines" % order_id)
    due = dates.add_days(day, order["lead_days"])
    conn.execute("UPDATE purchase_orders SET state = 'sent', sent = ?, expected = ? WHERE id = ?",
                 (day.isoformat(), due.isoformat(), order_id))
    audit.record(conn, "purchase", order_id, "send", expected=due.isoformat())
    return due


def receive(conn, order_id, code, count, day):
    """One part of a delivery. The order is closed when every line is complete."""
    order = get(conn, order_id)
    if order["state"] != "sent":
        raise HireError("order %s is not waiting for a delivery" % order_id)
    checks.positive(count, "the count")
    open_lines = [line for line in lines(conn, order_id)
                  if line["code"] == code.upper() and line["received"] < line["count"]]
    if count > sum(line["count"] - line["received"] for line in open_lines):
        raise HireError("that is more of %s than order %s still expects" % (code, order_id))
    parts.move(conn, code, count, "received", day, "order %d" % order_id)
    for line in open_lines:
        take = min(count, line["count"] - line["received"])
        conn.execute("UPDATE purchase_lines SET received = received + ? WHERE id = ?", (take, line["id"]))
        count -= take
        if not count:
            break
    if all(line["received"] >= line["count"] for line in lines(conn, order_id)):
        conn.execute("UPDATE purchase_orders SET state = 'complete' WHERE id = ?", (order_id,))
    audit.record(conn, "purchase", order_id, "receive", part=code.upper())


def cancel(conn, order_id):
    order = get(conn, order_id)
    if order["state"] == "complete" or any(line["received"] for line in lines(conn, order_id)):
        raise HireError("order %s has been delivered, it cannot be cancelled" % order_id)
    conn.execute("UPDATE purchase_orders SET state = 'cancelled' WHERE id = ?", (order_id,))
    audit.record(conn, "purchase", order_id, "cancel", state="cancelled")


def listing(conn, state=None):
    sql = ("SELECT o.*, s.name AS supplier_name FROM purchase_orders o JOIN suppliers s ON s.id = o.supplier_id "
           "%s ORDER BY o.id")
    if state is None:
        return conn.execute(sql % "").fetchall()
    return conn.execute(sql % "WHERE o.state = ?", (state,)).fetchall()


def overdue(conn, day):
    """Sent orders that should have been delivered before that day."""
    return [order for order in listing(conn, "sent") if order["expected"] < day.isoformat()]
