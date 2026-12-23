"""Order states."""
import logging
import sqlite3

log = logging.getLogger("orders")

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (order_id TEXT PRIMARY KEY, payment TEXT, job TEXT, status TEXT NOT NULL,
                                   amount_minor INTEGER NOT NULL, created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS dead_letter (event_id TEXT PRIMARY KEY, type TEXT, body TEXT, code TEXT);
"""


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def create(conn, order_id, payment, job, amount_minor, shop, now=0, items=1, method="card"):
    conn.execute("INSERT INTO orders VALUES (?, ?, ?, 'new', ?, ?)", (order_id, payment, job, amount_minor, now))
    log.info("order received order=%s payment=%s job=%s shop=%s amount=%d items=%d method=%s",
             order_id, payment, job, shop, amount_minor, items, method)


def set_status(conn, job, status):
    conn.execute("UPDATE orders SET status = ? WHERE job = ?", (status, job))
    log.info("order status=%s job=%s", status, job)


def note_shipment(job, carrier):
    log.info("shipment noted job=%s carrier=%s", job, carrier)


def status_of(conn, order_id):
    row = conn.execute("SELECT status FROM orders WHERE order_id = ?", (order_id,)).fetchone()
    return row["status"] if row else None
