import unittest

from checkout_api.loyalty_points import inbox, store


def message(order, step, points):
    return {"event": "%s:%s" % (order, step), "order": order, "member": "M-1", "points": points, "at": "2026-02-03T10:00:00Z"}


class LoyaltyPointsTest(unittest.TestCase):
    def test_a_step_counts_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        for one in (message("ord_1", "paid", 12), message("ord_1", "paid", 12), message("ord_2", "paid", 5)):
            inbox.take(conn, one)
        self.assertEqual(inbox.total(conn, "M-1"), 17)


if __name__ == "__main__":
    unittest.main()
