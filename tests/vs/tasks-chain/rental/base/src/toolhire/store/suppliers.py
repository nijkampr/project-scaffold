"""The firms the shop buys parts from."""
import sqlite3

from toolhire.errors import HireError
from toolhire.rules import checks
from toolhire.store import audit


def add(conn, name, town=None, email=None, phone=None, lead_days=7):
    name = checks.name(name, "a supplier")
    checks.not_negative(lead_days, "the delivery time")
    try:
        new = conn.execute("INSERT INTO suppliers (name, town, email, phone, lead_days) VALUES (?, ?, ?, ?, ?)",
                           (name, town, email, phone, lead_days)).lastrowid
    except sqlite3.IntegrityError:
        raise HireError("there is already a supplier %s" % name)
    audit.record(conn, "supplier", new, "create", name=name)
    return new


def get(conn, supplier_id):
    row = conn.execute("SELECT * FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
    if row is None:
        raise HireError("no supplier %s" % supplier_id)
    return row


def listing(conn, all_of_them=False):
    sql = "SELECT * FROM suppliers"
    if not all_of_them:
        sql += " WHERE active = 1"
    return conn.execute(sql + " ORDER BY name, id").fetchall()


def change(conn, supplier_id, town=None, email=None, phone=None, lead_days=None):
    """Only what is given changes."""
    get(conn, supplier_id)
    fields = {"town": town, "email": email, "phone": phone, "lead_days": lead_days}
    fields = {key: value for key, value in fields.items() if value is not None}
    if not fields:
        raise HireError("nothing to change")
    if "lead_days" in fields:
        checks.not_negative(fields["lead_days"], "the delivery time")
    columns = ", ".join("%s = ?" % key for key in sorted(fields))
    conn.execute("UPDATE suppliers SET %s WHERE id = ?" % columns, [fields[key] for key in sorted(fields)] + [supplier_id])
    audit.record(conn, "supplier", supplier_id, "change", **fields)


def drop(conn, supplier_id):
    """A supplier is set aside, not deleted: old orders keep pointing at it."""
    get(conn, supplier_id)
    conn.execute("UPDATE suppliers SET active = 0 WHERE id = ?", (supplier_id,))
    audit.record(conn, "supplier", supplier_id, "drop", active=0)
