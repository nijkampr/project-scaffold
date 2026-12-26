import unittest

from settlement_worker.weigh_growers import pay, store


class Growers(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO checks VALUES ('utrecht', 1, '2026-01-20T06:00:00Z', 20)")
        self.conn.execute("INSERT INTO deliveries VALUES ('GD-1', 'utrecht', 1, 'hofman', 100, 10020, "
                          "'2026-01-20T08:00:00Z')")

    def test_the_check_comes_off(self):
        pay.run(self.conn, "2026-01-21")
        self.assertEqual(tuple(self.conn.execute("SELECT grams, cents FROM payments").fetchone()), (10000, 1000))

    def test_a_delivery_is_paid_once(self):
        pay.run(self.conn, "2026-01-21")
        self.assertEqual(pay.run(self.conn, "2026-01-22"), [])


if __name__ == "__main__":
    unittest.main()
