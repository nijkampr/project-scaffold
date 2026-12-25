import unittest

from settlement_worker.loyal_vouchers import run, store


class LoyalVouchersTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def voucher(self, ident, day, state="open"):
        self.conn.execute("INSERT INTO vouchers VALUES (?, 'LA-1', 500, 'mail', ?, ?, ?)", (ident, day, day, state))

    def test_a_voucher_a_year_old_lapses(self):
        self.voucher("VC-1", "2025-01-20")
        self.voucher("VC-2", "2025-02-20")
        self.voucher("VC-3", "2025-01-02", "used")
        self.assertEqual(run.run(self.conn, "2026-01-21"), ["VC-1"])


if __name__ == "__main__":
    unittest.main()
