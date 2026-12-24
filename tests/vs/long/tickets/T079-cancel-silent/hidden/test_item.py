import unittest

import helpers
from checkout_api import config, orders, sweeper

NOW = 10_000_000


def store():
    conn = orders.connect()
    for order_id, age, status in (("o1", 101, "new"), ("o2", 100, "new"), ("o3", 999999, "pending"),
                                  ("o4", 999999, "paid")):
        orders.create(conn, order_id, "pay_" + order_id, "J-" + order_id, 900, "corner-shop", now=NOW - age)
        conn.execute("UPDATE orders SET status = ? WHERE order_id = ?", (status, order_id))
    return conn


def cancel(conn):
    return list(sweeper.cancel_unanswered(conn, NOW, config.load({"sweeper.age_seconds": 100})))


class CancelUnanswered(unittest.TestCase):
    def test_f_an_old_new_order_is_cancelled(self):
        conn = store()
        found = cancel(conn)
        self.assertIn("o1", found)
        self.assertNotIn("o2", found)
        self.assertIn(orders.status_of(conn, "o1"), ("cancelled", None))
        self.assertEqual(orders.status_of(conn, "o2"), "new")

    def test_f_waiting_transfers_stay_pending(self):
        conn = store()
        found = cancel(conn)
        self.assertEqual([x for x in found if x in ("o3", "o4")], [])
        self.assertEqual((orders.status_of(conn, "o3"), orders.status_of(conn, "o4")), ("pending", "paid"))

    def test_r_keep(self):
        conn = store()
        cancel(conn)
        self.assertEqual(orders.status_of(conn, "o1"), "cancelled")

    def test_r_logline(self):
        heard = helpers.Heard("")
        try:
            cancel(store())
        finally:
            heard.close()
        lines = [r.getMessage() for r in heard.records if r.getMessage().startswith("order cancelled unanswered")]
        self.assertEqual(len(lines), 1)
        self.assertIn("job=J-o1", lines[0])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
