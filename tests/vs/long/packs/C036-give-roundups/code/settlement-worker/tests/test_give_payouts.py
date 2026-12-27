import sqlite3
import unittest

from settlement_worker.give_payouts import pay, send, store


class Payouts(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.gifts = sqlite3.connect(":memory:")
        self.gifts.row_factory = sqlite3.Row
        self.addCleanup(self.conn.close)
        self.addCleanup(self.gifts.close)
        self.gifts.executescript("CREATE TABLE months (first_day, last_day); CREATE TABLE turns (from_at, charity, why);"
                                 "CREATE TABLE gifts (order_no, charity, cents, state, placed_at, deliver_on);")
        self.gifts.execute("INSERT INTO months VALUES ('2026-01-05', '2026-02-01')")
        self.gifts.execute("INSERT INTO turns VALUES ('2026-01-05T00:00:00Z', 'animal-rest', '')")

    def gift(self, order, cents, state="ok", day="2026-01-07"):
        self.gifts.execute("INSERT INTO gifts VALUES (?, 'animal-rest', ?, ?, ?, ?)", (order, cents, state, day + "T09:00:00Z", day))

    def test_one_payout_for_a_month_that_has_ended(self):
        self.gift("TC1", 30)
        self.gift("TC2", 40)
        self.gift("TC3", 50, state="cancelled")
        pay.run(self.conn, self.gifts, "2026-02-02")
        self.assertEqual(tuple(self.conn.execute("SELECT charity, cents FROM payouts").fetchone()), ("animal-rest", 70))

    def test_a_month_that_still_runs_is_not_paid(self):
        self.gift("TC1", 30)
        self.assertEqual(pay.run(self.conn, self.gifts, "2026-01-30"), [])

    def test_a_month_is_paid_once_and_sent(self):
        self.gift("TC1", 30)
        pay.run(self.conn, self.gifts, "2026-02-02")
        self.assertEqual(pay.run(self.conn, self.gifts, "2026-02-03"), [])
        self.assertEqual(send.send(self.conn, "2026-02-04"), (1, 30))


if __name__ == "__main__":
    unittest.main()
