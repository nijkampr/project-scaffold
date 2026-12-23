"""Customers."""
from toolhire.errors import HireError
from toolhire.store import audit


def add(conn, name, street=None, town=None, email=None, phone=None):
    name = name.strip()
    if not name:
        raise HireError("a customer needs a name")
    new = conn.execute("INSERT INTO customers (name, street, town, email, phone) VALUES (?, ?, ?, ?, ?)",
                       (name, street, town, email, phone)).lastrowid
    audit.record(conn, "customer", new, "create", name=name)
    return new


def get(conn, customer_id):
    row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    if row is None:
        raise HireError("no customer %s" % customer_id)
    return row


def listing(conn):
    return conn.execute("SELECT * FROM customers ORDER BY name, id").fetchall()


def set_blocked(conn, customer_id, blocked):
    get(conn, customer_id)
    conn.execute("UPDATE customers SET blocked = ? WHERE id = ?", (int(blocked), customer_id))
    audit.record(conn, "customer", customer_id, "block" if blocked else "unblock", blocked=int(blocked))
