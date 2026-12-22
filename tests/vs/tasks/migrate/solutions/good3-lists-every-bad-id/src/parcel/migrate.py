"""Migrate a version 1 orders database (price in euros) to version 2 (price_cents). See docs/migration.md."""

import os
import shutil
import sqlite3
from decimal import ROUND_HALF_UP, Decimal


class MigrationError(ValueError):
    pass


def _cents(price):
    if isinstance(price, bool) or not isinstance(price, (int, float)):
        raise ValueError("price is not a number")
    d = Decimal(repr(price))
    if not d.is_finite():
        raise ValueError("price is not finite")
    if d < 0:
        raise ValueError("price is negative")
    return int((d * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def migrate(path):
    try:
        return _migrate(path)
    except (OSError, sqlite3.Error) as e:
        raise MigrationError("cannot migrate %s: %s" % (path, e)) from e


def _migrate(path):
    conn = sqlite3.connect(path, isolation_level=None)
    try:
        has_orders = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'orders'").fetchone()
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if not has_orders:
            raise MigrationError("%s has no orders table" % path)
        if version == 2:
            return False
        if version != 1:
            raise MigrationError("cannot migrate user_version %d" % version)
        backup = path + ".v1.bak"
        if os.path.exists(backup):
            raise MigrationError("backup %s exists already" % backup)
        rows = conn.execute("SELECT id, created, weight_g, zone, price FROM orders ORDER BY id").fetchall()
        converted = []
        bad = []
        for oid, created, weight_g, zone, price in rows:
            try:
                converted.append((oid, created, weight_g, zone, _cents(price)))
            except ValueError:
                bad.append(oid)
        if bad:
            raise MigrationError("bad price in orders %s (the lowest is %d)" % (", ".join(str(i) for i in bad), bad[0]))
        shutil.copyfile(path, backup)
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute("""CREATE TABLE orders_v2 (
  id INTEGER PRIMARY KEY,
  created TEXT NOT NULL,
  weight_g INTEGER NOT NULL,
  zone INTEGER NOT NULL,
  price_cents INTEGER NOT NULL
)""")
            conn.executemany("INSERT INTO orders_v2 VALUES (?, ?, ?, ?, ?)", converted)
            conn.execute("DROP TABLE orders")
            conn.execute("ALTER TABLE orders_v2 RENAME TO orders")
            conn.execute("PRAGMA user_version = 2")
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        return True
    finally:
        conn.close()
