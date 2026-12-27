import unittest

from checkout_api.deposit_charges import charge, store

RATES = {"bottle": 25, "glass": 15}


class DepositChargesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def drop(self, report, order_no, lines, drop_no=1, at="2026-01-20T10:00:00Z"):
        self.conn.execute("INSERT OR IGNORE INTO products VALUES ('water', 'bottle', 6)")
        self.conn.execute("INSERT OR IGNORE INTO products VALUES ('bread', 'none', 0)")
        self.conn.execute("INSERT INTO drops VALUES (?, ?, ?, 'KL-000001', ?)", (report, order_no, drop_no, at))
        self.conn.executemany("INSERT INTO drop_lines VALUES (?, ?, ?)", [(report, sku, qty) for sku, qty in lines])

    def test_a_charge_for_what_was_delivered(self):
        self.drop("DR-1", "DG100001", [("water", 2), ("bread", 1)])
        self.assertEqual([r["cents"] for r in charge.run(self.conn, "2026-01-21", RATES)], [300])
        self.assertEqual(charge.run(self.conn, "2026-01-22", RATES), [])

    def test_no_bottle_no_charge(self):
        self.drop("DR-1", "DG100001", [("bread", 3)])
        self.assertEqual(charge.run(self.conn, "2026-01-21", RATES), [])

    def test_what_is_waived_is_not_charged(self):
        self.drop("DR-1", "DG100001", [("water", 1)])
        self.conn.execute("INSERT INTO waived VALUES ('DG100001', 1, 'Sanne de Wit', '2026-01-20')")
        self.assertEqual(charge.run(self.conn, "2026-01-21", RATES), [])

if __name__ == "__main__":
    unittest.main()
