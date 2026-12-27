import sqlite3
import unittest

from settlement_worker.give_thanks import store, tell


class Thanks(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.payouts = sqlite3.connect(":memory:")
        self.payouts.row_factory = sqlite3.Row
        self.addCleanup(self.conn.close)
        self.addCleanup(self.payouts.close)
        self.payouts.executescript("CREATE TABLE payouts (id, charity, state, sent_on); CREATE TABLE lines (payout, order_no, cents);"
                                   "INSERT INTO payouts VALUES ('PO-1', 'animal-rest', 'sent', '2026-02-04');"
                                   "INSERT INTO lines VALUES ('PO-1', 'TC1', 90);")

    def test_one_message_for_each_order_once(self):
        self.assertEqual(len(tell.tell(self.conn, self.payouts, "2026-02-05")), 1)
        self.assertEqual(tell.tell(self.conn, self.payouts, "2026-02-06"), [])


if __name__ == "__main__":
    unittest.main()
