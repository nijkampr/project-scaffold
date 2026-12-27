import unittest

from settlement_worker.pass_renewals import bank, run, store

PRICES = {"month_cents": 799, "year_cents": 7999}


class PassRenewalsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def a_pass(self, until="2026-01-30", renew=1):
        self.conn.execute("INSERT INTO passes VALUES ('PS-1', 'M-1', 'month', ?, ?)", (until, renew))

    def test_a_pass_that_ran_out_is_charged_once(self):
        self.a_pass()
        self.assertEqual(len(run.run(self.conn, "2026-01-31", PRICES, 0)), 1)
        self.assertEqual(run.run(self.conn, "2026-01-31", PRICES, 0), [])

    def test_a_paid_charge_moves_the_last_day(self):
        self.a_pass()
        charge, = run.run(self.conn, "2026-01-31", PRICES, 0)
        bank.answer(self.conn, charge, "paid", "2026-01-31")
        self.assertEqual(self.conn.execute("SELECT until_day FROM passes").fetchone()[0], "2026-03-01")

    def test_a_cancelled_pass_is_not_charged(self):
        self.a_pass(renew=0)
        self.assertEqual(run.run(self.conn, "2026-01-31", PRICES, 0), [])


if __name__ == "__main__":
    unittest.main()
