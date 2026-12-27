import unittest

from checkout_api.bag_charges import collect, store, take

CENTS = {"paper": 25, "cool": 100}


class BagChargesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def send(self, msg, order="BG1000001", hall="utr", paper=2, cool=1, at="2026-01-20T08:00:00Z"):
        return take.take(self.conn, {"type": "packed", "msg": msg, "order": order, "customer": "CU-00001", "hall": hall,
                                     "bags": {"paper": paper, "cool": cool}, "at": at}, CENTS)

    def owed(self):
        return self.conn.execute("SELECT COALESCE(SUM(cents), 0) FROM charges").fetchone()[0]

    def test_a_charge_for_each_kind(self):
        self.send("PL-1")
        self.assertEqual(self.owed(), 150)

    def test_a_message_that_comes_twice(self):
        self.send("PL-1")
        self.send("PL-1")
        self.assertEqual(self.owed(), 150)

    def test_nothing_for_a_cancelled_order(self):
        take.take(self.conn, {"type": "cancel", "order": "BG1000001", "at": "2026-01-19T20:00:00Z"}, CENTS)
        self.send("PL-1")
        self.assertEqual(self.owed(), 0)

    def test_open_charges_are_collected_once(self):
        self.send("PL-1")
        self.assertEqual(collect.collect(self.conn, "2026-01-22"), (2, 150))
        self.assertEqual(collect.collect(self.conn, "2026-01-26"), (0, 0))


if __name__ == "__main__":
    unittest.main()
