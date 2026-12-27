import unittest

from settlement_worker.deposit_letters import store, write


class DepositLettersTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def payout(self, ident, cents, state="sent", paid_on="2026-01-15"):
        self.conn.execute("INSERT INTO payouts VALUES (?, 'KL-000001', ?, ?, ?)", (ident, cents, state, paid_on))

    def test_a_letter_per_week_of_the_transfers(self):
        self.payout("PO-1", 100)
        self.payout("PO-2", 50)
        self.payout("PO-3", 75, "paid")
        self.assertEqual(write.run(self.conn, "2026-01-21"), ["LT-20260112-KL-000001"])
        self.assertEqual(self.conn.execute("SELECT cents FROM letters").fetchone()[0], 150)
        self.assertEqual(write.run(self.conn, "2026-01-22"), [])

if __name__ == "__main__":
    unittest.main()
