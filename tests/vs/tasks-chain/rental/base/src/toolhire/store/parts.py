"""Spare parts: what is on the shelf and every movement of it.

The number on hand is the sum of the movements, so there is no total that can drift away from its history.
"""
import sqlite3

from toolhire.errors import HireError
from toolhire.rules import checks, stock
from toolhire.store import audit, suppliers

REASONS = ("received", "used", "count", "lost")


def add(conn, code, name, supplier_id, cost_cents, reorder_level=0, order_size=1):
    code = checks.name(code, "a part").upper()
    name = checks.name(name, "a part")
    suppliers.get(conn, supplier_id)
    checks.not_negative(cost_cents, "the cost")
    checks.not_negative(reorder_level, "the reorder level")
    checks.positive(order_size, "the order size")
    try:
        new = conn.execute("INSERT INTO parts (code, name, supplier_id, cost_cents, reorder_level, order_size) "
                           "VALUES (?, ?, ?, ?, ?, ?)",
                           (code, name, supplier_id, cost_cents, reorder_level, order_size)).lastrowid
    except sqlite3.IntegrityError:
        raise HireError("there is already a part %s" % code)
    audit.record(conn, "part", new, "create", code=code, cost=cost_cents)
    return new


def get(conn, code):
    row = conn.execute("SELECT p.*, s.name AS supplier_name FROM parts p JOIN suppliers s ON s.id = p.supplier_id "
                       "WHERE p.code = ?", (code.upper(),)).fetchone()
    if row is None:
        raise HireError("no part %s" % code)
    return row


def on_hand(conn, part_id):
    return conn.execute("SELECT COALESCE(SUM(count), 0) FROM part_moves WHERE part_id = ?", (part_id,)).fetchone()[0]


def on_order(conn, part_id):
    """Ordered at a supplier and not yet received."""
    return conn.execute("SELECT COALESCE(SUM(l.count - l.received), 0) FROM purchase_lines l "
                        "JOIN purchase_orders o ON o.id = l.order_id WHERE l.part_id = ? AND o.state = 'sent'",
                        (part_id,)).fetchone()[0]


def move(conn, code, count, reason, day, note=""):
    """Put parts on the shelf (a count above zero) or take them off (below zero)."""
    part = get(conn, code)
    checks.one_of(reason, REASONS, "the reason of a movement")
    if count == 0:
        raise HireError("a movement of no parts")
    if on_hand(conn, part["id"]) + count < 0:
        raise HireError("there are only %d of %s" % (on_hand(conn, part["id"]), part["code"]))
    conn.execute("INSERT INTO part_moves (part_id, date, count, reason, note) VALUES (?, ?, ?, ?, ?)",
                 (part["id"], day.isoformat(), count, reason, note))
    audit.record(conn, "part", part["id"], "move", count=count, why=reason)


def counted(conn, code, count, day):
    """A count of the shelf: the difference with the books becomes a movement. Returns the difference."""
    checks.not_negative(count, "a count")
    part = get(conn, code)
    difference = count - on_hand(conn, part["id"])
    if difference:
        move(conn, code, difference, "count", day)
    return difference


def moves(conn, code):
    part = get(conn, code)
    return conn.execute("SELECT * FROM part_moves WHERE part_id = ? ORDER BY date, id", (part["id"],)).fetchall()


def listing(conn, supplier_id=None):
    sql = ("SELECT p.*, s.name AS supplier_name FROM parts p JOIN suppliers s ON s.id = p.supplier_id "
           "%s ORDER BY p.code")
    if supplier_id is None:
        return conn.execute(sql % "").fetchall()
    return conn.execute(sql % "WHERE p.supplier_id = ?", (supplier_id,)).fetchall()


def shortages(conn, supplier_id=None):
    """(part, on hand, on order, to order) of every part that has to be ordered."""
    found = []
    for part in listing(conn, supplier_id):
        have, coming = on_hand(conn, part["id"]), on_order(conn, part["id"])
        wanted = stock.to_order(have, part["reorder_level"], part["order_size"], coming)
        if wanted:
            found.append((part, have, coming, wanted))
    return found


def shelf_value(conn):
    return stock.value_of((on_hand(conn, part["id"]), part["cost_cents"]) for part in listing(conn))
