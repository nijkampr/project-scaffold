import unittest

from settlement_worker.park_recharge import bill, charge, store

DAY = "2026-01-31"


class RechargeTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executemany("INSERT INTO vans VALUES (?, ?)", [("VA-101-K", "veldhof"), ("PO-201-K", "")])

    def fine(self, plate, driven_by):
        self.conn.execute("INSERT INTO fines VALUES ('PN-1', 'utrecht', ?, '2026-01-27T10:00:00Z', 7000, '2026-01-30', ?)",
                          (plate, driven_by))
        charge.run(self.conn, DAY, 1000)
        return tuple(self.conn.execute("SELECT carrier, cents, fee FROM charges").fetchone())

    def test_the_carrier_of_the_round_pays(self):
        self.assertEqual(self.fine("PO-201-K", "brandts"), ("brandts", 7000, 1000))

    def test_what_nobody_drove_is_our_own_cost(self):
        self.assertEqual(self.fine("PO-201-K", ""), ("company", 7000, 0))

    def test_a_fine_is_charged_once(self):
        self.fine("VA-101-K", "veldhof")
        self.assertEqual(charge.run(self.conn, DAY, 1000), [])

    def test_monday_bills_what_is_open(self):
        self.fine("VA-101-K", "veldhof")
        self.assertEqual(bill.run(self.conn, "2026-02-02"), ["PC-1"])
        self.assertEqual(bill.run(self.conn, "2026-02-09"), [])


if __name__ == "__main__":
    unittest.main()
