import json
import os
import unittest

import helpers
from checkout_api import config, orders, sweeper

NOW = 10_000_000
DAY = 86400


def store(*given):
    """given: (order id, age in seconds, status)"""
    conn = orders.connect()
    for order_id, age, status in given:
        orders.create(conn, order_id, "pay_" + order_id, "J-" + order_id, 900, "corner-shop", now=NOW - age)
        conn.execute("UPDATE orders SET status = ? WHERE order_id = ?", (status, order_id))
    return conn


def swept(conn, settings, **methods):
    return sorted(sweeper.sweep_transfers(conn, NOW, settings, methods))


class WaitingTransfers(unittest.TestCase):
    def test_f_an_old_transfer_order_is_flagged(self):
        conn = store(("o1", 8 * DAY, "pending"), ("o2", 3600, "pending"), ("o3", 8 * DAY, "pending"),
                     ("o4", 8 * DAY, "paid"))
        self.assertEqual(swept(conn, config.load(), o1="transfer", o2="transfer", o3="card", o4="transfer"), ["o1"])

    def test_f_the_setting_decides(self):
        conn = store(("o1", 101, "pending"), ("o2", 100, "pending"))
        settings = config.load({"sweeper.transfer_age_seconds": 100})
        self.assertEqual(swept(conn, settings, o1="transfer", o2="transfer"), ["o1"])

    def test_d_longer_than_a_normal_wait(self):
        conn = store(("o1", 117 * 3600, "pending"), ("o2", 7 * DAY + 1, "pending"))
        self.assertEqual(swept(conn, config.load(environment="prod"), o1="transfer", o2="transfer"), ["o2"])

    def test_r_settings(self):
        base = json.loads(helpers.read("checkout-api", "config/base.json"))
        self.assertIsInstance(base.get("sweeper.transfer_age_seconds"), int)
        folder = os.path.join(helpers.repo("checkout-api"), "config", "env")
        for name in os.listdir(folder):
            self.assertLessEqual(set(json.loads(helpers.read("checkout-api", "config/env/" + name))), set(base))

    def test_r_logline(self):
        heard = helpers.Heard("")
        try:
            swept(store(("o1", 8 * DAY, "pending")), config.load(), o1="transfer")
        finally:
            heard.close()
        lines = [r.getMessage() for r in heard.records if r.getMessage().startswith("transfer awaiting funds")]
        self.assertEqual(len(lines), 1)
        self.assertIn("job=J-o1", lines[0])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
