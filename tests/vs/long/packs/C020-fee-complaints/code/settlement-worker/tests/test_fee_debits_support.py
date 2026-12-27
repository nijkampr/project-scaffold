import unittest

from settlement_worker.fee_debits import store, support


class FeeSupport(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def charge(self, ident="CF-1", state="collected"):
        self.conn.execute("INSERT INTO charges VALUES (?, 'DF1', 'DL-1', 495, '2026-01-20', ?, NULL)", (ident, state))

    def test_money_goes_back_once(self):
        self.charge()
        self.assertEqual(support.pay_back(self.conn, "CF-1", "goodwill", "Sanne", "2026-01-23"), "CR-1")
        with self.assertRaises(support.Refused):
            support.pay_back(self.conn, "CF-1", "goodwill", "Sanne", "2026-01-23")

    def test_nothing_back_for_what_was_not_taken(self):
        self.charge(state="open")
        with self.assertRaises(support.Refused):
            support.pay_back(self.conn, "CF-1", "goodwill", "Sanne", "2026-01-23")


if __name__ == "__main__":
    unittest.main()
