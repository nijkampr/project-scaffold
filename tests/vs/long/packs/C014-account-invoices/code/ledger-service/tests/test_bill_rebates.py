import unittest

from ledger_service.bill_rebates import run, store


class BillRebates(unittest.TestCase):
    def test_over_the_month_before(self):
        conn = store.connect(":memory:")
        for line, cents, day in (("BL-1", 60000, "2026-01-02"), ("BL-2", 9000, "2025-12-31")):
            conn.execute("INSERT INTO deliveries VALUES (?, 'BA-1', ?, ?)", (line, cents, day))
        self.assertEqual(run.run(conn, "2026-01-31"), [])
        self.assertEqual(run.run(conn, "2026-02-01"), ["BA-1"])
        self.assertEqual(conn.execute("SELECT cents FROM rebates").fetchone()[0], 1200)


if __name__ == "__main__":
    unittest.main()
