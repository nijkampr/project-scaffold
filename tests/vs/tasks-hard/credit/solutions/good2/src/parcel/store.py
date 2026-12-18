import sqlite3

SCHEMA = """CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  created TEXT NOT NULL,
  weight_g INTEGER NOT NULL,
  zone INTEGER NOT NULL,
  price_cents INTEGER NOT NULL
);
CREATE TABLE credits (
  id INTEGER PRIMARY KEY,
  order_id INTEGER NOT NULL,
  parcel INTEGER NOT NULL,
  cents INTEGER NOT NULL,
  reason TEXT NOT NULL
);"""


CREDITS = "CREATE TABLE IF NOT EXISTS credits (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, parcel INTEGER NOT NULL, cents INTEGER NOT NULL, reason TEXT NOT NULL)"


def connect(path):
    conn = sqlite3.connect(path)
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'orders'").fetchone():
        conn.executescript(SCHEMA)
        conn.execute("PRAGMA user_version = 2")
    conn.execute(CREDITS)
    conn.commit()
    return conn


def add_order(conn, created, weight_g, zone, price_cents):
    cur = conn.execute(
        "INSERT INTO orders (created, weight_g, zone, price_cents) VALUES (?, ?, ?, ?)",
        (created, weight_g, zone, price_cents))
    conn.commit()
    return cur.lastrowid


def orders(conn):
    cur = conn.execute("SELECT id, created, weight_g, zone, price_cents FROM orders ORDER BY id")
    names = [d[0] for d in cur.description]
    return [dict(zip(names, row)) for row in cur.fetchall()]


def add_credit(conn, order_id, parcel, cents, reason):
    cur = conn.execute("INSERT INTO credits (order_id, parcel, cents, reason) VALUES (?, ?, ?, ?)", (order_id, parcel, cents, reason))
    conn.commit()
    return cur.lastrowid


def credits(conn, order_id):
    cur = conn.execute("SELECT id, order_id, parcel, cents, reason FROM credits WHERE order_id = ? ORDER BY id", (order_id,))
    names = [d[0] for d in cur.description]
    return [dict(zip(names, row)) for row in cur.fetchall()]
