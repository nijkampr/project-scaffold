import unittest

from checkout_api.tip_handovers import store, take


def message(number, order="TG1", driver="DR-101", boxes=3):
    return {"msg": "HM-%d" % number, "order": order, "driver": driver, "carrier": "veldhof", "boxes": boxes,
            "at": "2026-01-13T11:00:00Z"}


class Take(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_handover(self):
        self.assertTrue(take.take(self.conn, message(1)))
        self.assertEqual(self.conn.execute("SELECT driver FROM orders").fetchone()[0], "DR-101")

    def test_a_message_that_comes_twice(self):
        take.take(self.conn, message(1))
        take.take(self.conn, message(1))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0], 1)

    def test_each_order_has_its_own_row(self):
        take.take(self.conn, message(1))
        take.take(self.conn, message(2, order="TG2", driver="DR-102"))
        self.assertEqual([tuple(row) for row in self.conn.execute("SELECT order_no, driver FROM orders ORDER BY order_no")],
                         [("TG1", "DR-101"), ("TG2", "DR-102")])


if __name__ == "__main__":
    unittest.main()
