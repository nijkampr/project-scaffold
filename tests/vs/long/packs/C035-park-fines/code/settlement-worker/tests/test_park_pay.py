import unittest

from settlement_worker.park_pay import run, store


class PayTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def owed(self, dated, came_on="2026-01-21"):
        self.conn.execute("INSERT INTO payables VALUES ('PN-1', 'utrecht', 7000, 4900, ?, ?)", (dated, came_on))

    def paid(self, day="2026-01-22"):
        run.run(self.conn, day)
        return [r[0] for r in self.conn.execute("SELECT cents FROM payments")]

    def test_paid_soon_at_the_lower_amount(self):
        self.owed("2026-01-20")
        self.assertEqual(self.paid(), [4900])

    def test_too_late_for_the_lower_amount(self):
        self.owed("2026-01-20")
        self.assertEqual(self.paid("2026-02-05"), [7000])

    def test_a_notice_is_paid_once(self):
        self.owed("2026-01-20")
        self.paid()
        self.assertEqual(run.run(self.conn, "2026-01-23"), [])
        self.assertEqual(run.send(self.conn, "2026-01-22"), ["PY-1"])
        self.assertEqual(run.send(self.conn, "2026-01-27"), [])


if __name__ == "__main__":
    unittest.main()
