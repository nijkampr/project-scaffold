import sqlite3
import unittest

import helpers
from checkout_api import coupons, migrations, orders


def store(uses=2):
    conn = orders.connect()
    migrations.apply(conn, migrations.STEPS)
    coupons.add(conn, "spring", "fixed", 500, uses, expires=10)
    coupons.redeem(conn, "spring", "o-1", 900, now=1)
    return conn


def left(conn):
    return conn.execute("SELECT uses_left FROM coupons WHERE code = 'SPRING'").fetchone()[0]


class Release(unittest.TestCase):
    def test_f_the_use_comes_back(self):
        conn = store()
        self.assertEqual((left(conn), coupons.release(conn, "o-1"), left(conn)), (1, 1, 2))
        self.assertEqual(coupons.release(conn, "o-none"), 0)

    def test_f_only_once(self):
        conn = store()
        coupons.release(conn, "o-1")
        self.assertEqual((coupons.release(conn, "o-1"), coupons.release(conn, "o-1"), left(conn)), (0, 0, 2))

    def test_f_redeemed_again_takes_a_use_again(self):
        conn = store(uses=1)
        coupons.release(conn, "o-1")
        self.assertEqual((coupons.redeem(conn, "spring", "o-1", 900, now=1), left(conn)), (500, 0))
        self.assertEqual(coupons.redeem(conn, "spring", "o-2", 900, now=1), 0)
        self.assertEqual((coupons.release(conn, "o-1"), left(conn)), (1, 1))

    def test_r_keep(self):
        conn = store()
        coupons.release(conn, "o-1")
        self.assertEqual([tuple(r) for r in conn.execute("SELECT code, order_id FROM coupon_uses")],
                         [("SPRING", "o-1")])

    def test_r_migrate(self):
        # a store as it was shipped: the tables of the first steps, those steps marked as done
        conn = sqlite3.connect(":memory:")  # not orders.connect(), which may run the steps itself
        conn.row_factory = sqlite3.Row
        conn.executescript(
            "CREATE TABLE orders (order_id TEXT PRIMARY KEY, payment TEXT, job TEXT, status TEXT NOT NULL,"
            "                     amount_minor INTEGER NOT NULL, created_at INTEGER NOT NULL);"
            "CREATE TABLE coupons (code TEXT PRIMARY KEY, kind TEXT, value INTEGER, uses_left INTEGER, expires INTEGER);"
            "CREATE TABLE coupon_uses (code TEXT, order_id TEXT, PRIMARY KEY (code, order_id));"
            "CREATE TABLE request_keys (key TEXT PRIMARY KEY, body_hash TEXT, answer TEXT, created_at INTEGER);"
            "CREATE TABLE outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT NOT NULL, sent INTEGER DEFAULT 0,"
            "                     attempts INTEGER DEFAULT 0);"
            "CREATE TABLE migrations (name TEXT PRIMARY KEY);"
            "INSERT INTO migrations (name) VALUES ('0001_coupons'), ('0002_request_keys'), ('0003_outbox');")
        migrations.apply(conn, migrations.STEPS)
        columns = [row[1] for row in conn.execute("PRAGMA table_info(coupon_releases)")]
        self.assertTrue({"code", "order_id"} <= set(columns))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
