import unittest

from settlement_worker.pass_surcharge import charge, store


class PassSurchargeTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def order(self, ident="TC1", day="2026-01-31"):
        self.conn.execute("INSERT INTO orders VALUES (?, 'M-1', '2026-01-30T09:00:00Z', ?, 'placed')", (ident, day))

    def test_a_saturday_costs_extra(self):
        self.order()
        self.assertEqual(charge.run(self.conn, "2026-01-31", 100, "2026-01-01"), ["TC1"])
        self.assertEqual(charge.run(self.conn, "2026-01-31", 100, "2026-01-01"), [])

    def test_a_pass_waives_it(self):
        self.order()
        self.conn.execute("INSERT INTO passes VALUES ('PS-1', 'M-1', '2026-01-01', '2026-03-01', '2026-01-01T08:00:00Z')")
        self.assertEqual(charge.run(self.conn, "2026-01-31", 100, "2026-01-01"), [])

    def test_a_weekday_is_free(self):
        self.order(day="2026-01-30")
        self.assertEqual(charge.run(self.conn, "2026-01-30", 100, "2026-01-01"), [])


if __name__ == "__main__":
    unittest.main()
