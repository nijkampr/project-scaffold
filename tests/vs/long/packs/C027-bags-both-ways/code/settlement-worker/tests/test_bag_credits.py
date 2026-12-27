import unittest

from settlement_worker.bag_credits import pay, run, store, take


class BagCreditsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def delivered(self, order, cool, day):
        take.take(self.conn, {"type": "delivered", "order": order, "customer": "CU-00001", "cool": cool, "day": day})

    def handin(self, msg, cool, day, order="BG1000002"):
        take.take(self.conn, {"type": "handin", "msg": msg, "order": order, "customer": "CU-00001", "cool": cool, "day": day})

    def cents(self):
        return self.conn.execute("SELECT COALESCE(SUM(cents), 0) FROM credits").fetchone()[0]

    def test_a_credit_per_hand_in_once(self):
        self.delivered("BG1000001", 2, "2026-01-19")
        self.handin("HM-1", 2, "2026-01-21")
        run.run(self.conn, "2026-01-22", 100)
        run.run(self.conn, "2026-01-23", 100)
        self.assertEqual(self.cents(), 200)

    def test_open_credits_are_paid_once(self):
        self.delivered("BG1000001", 1, "2026-01-19")
        self.handin("HM-1", 1, "2026-01-21")
        run.run(self.conn, "2026-01-22", 100)
        self.assertEqual(pay.pay(self.conn, "2026-01-22"), (1, 100))
        self.assertEqual(pay.pay(self.conn, "2026-01-26"), (0, 0))


if __name__ == "__main__":
    unittest.main()
