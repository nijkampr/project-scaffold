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
        shutil.copyfile(path, backup)
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute("ALTER TABLE orders ADD COLUMN price_cents INTEGER NOT NULL DEFAULT 0")
            for oid, price in conn.execute("SELECT id, price FROM orders ORDER BY id").fetchall():
                try:
                    cents = _cents(price)
                except ValueError as e:
                    raise MigrationError("order %d has a bad price (%s)" % (oid, e))
                conn.execute("UPDATE orders SET price_cents = ? WHERE id = ?", (cents, oid))
            conn.execute("ALTER TABLE orders DROP COLUMN price")
            conn.execute("PRAGMA user_version = 2")
            conn.execute("COMMIT")
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        return True
    finally:
        conn.close()
