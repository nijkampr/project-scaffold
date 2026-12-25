import unittest

from settlement_worker.tip_charges import charge, collect, store


class Charges(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def gift(self, order, cents=200, day="2026-01-12"):
        with self.conn:
            self.conn.execute("INSERT INTO gifts VALUES (?, ?)", (order, cents))
            self.conn.execute("INSERT INTO handovers VALUES (?, ?, ?)", ("HO-" + order, order, day))

    def cents(self):
        return [tuple(row) for row in self.conn.execute("SELECT order_no, cents FROM charges ORDER BY order_no")]

    def test_a_charge_once(self):
        self.gift("TG1")
        charge.run(self.conn, "2026-01-30", 24)
        charge.run(self.conn, "2026-01-31", 24)
        self.assertEqual(self.cents(), [("TG1", 200)])

    def test_nothing_for_a_tip_of_nothing(self):
        self.gift("TG1", cents=0)
        self.assertEqual(charge.run(self.conn, "2026-01-30", 24), [])

    def test_the_collection(self):
        self.gift("TG1")
        charge.run(self.conn, "2026-01-30", 24)
        self.assertEqual(collect.collect(self.conn, "2026-02-04"), 1)

    def test_a_charge_for_each_order(self):
        self.gift("TG1")
        self.gift("TG2", cents=300)
        charge.run(self.conn, "2026-01-30", 24)
        self.assertEqual(self.cents(), [("TG1", 200), ("TG2", 300)])

    def test_collected_once(self):
        self.gift("TG1")
        charge.run(self.conn, "2026-01-30", 24)
        collect.collect(self.conn, "2026-02-04")
        self.assertEqual(collect.collect(self.conn, "2026-02-11"), 0)

    def test_nothing_while_the_day_of_the_delivery_runs(self):
        self.gift("TG1", day="2026-01-29")
        self.assertEqual(charge.run(self.conn, "2026-01-30", 24), [])


if __name__ == "__main__":
    unittest.main()
