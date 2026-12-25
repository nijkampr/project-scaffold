import sqlite3
import unittest

from settlement_worker.plan_renewals import bank, run, store

PRICES = {"month": 600, "year": 7900}


class Renewals(unittest.TestCase):
    def setUp(self):
        self.conn, self.desk = store.connect(":memory:"), sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.desk.close)
        self.desk.execute("CREATE TABLE members (member TEXT, state TEXT)")

    def plan(self, member="MB-1", state="active", until="2026-01-20", kind="month"):
        self.desk.execute("INSERT INTO members VALUES (?, ?)", (member, state))
        self.conn.execute("INSERT INTO plans VALUES (?, ?, ?, 'card')", (member, kind, until))

    def rows(self):
        return [tuple(r) for r in self.conn.execute("SELECT from_day, cents, state FROM charges ORDER BY id")]

    def test_a_plan_that_is_due(self):
        self.plan()
        charge, = run.run(self.conn, self.desk, "2026-01-20", PRICES)
        bank.answer(self.conn, charge, "paid", "2026-01-20")
        self.assertEqual(run.run(self.conn, self.desk, "2026-01-21", PRICES), [])
        self.assertEqual(self.rows(), [("2026-01-20", 600, "paid")])

    def test_a_paused_member_is_not_charged(self):
        self.plan(state="paused")
        self.assertEqual(run.run(self.conn, self.desk, "2026-01-21", PRICES), [])

    def test_an_answer_only_for_a_charge_that_waits(self):
        self.plan()
        charge, = run.run(self.conn, self.desk, "2026-01-20", PRICES)
        self.assertTrue(bank.answer(self.conn, charge, "paid", "2026-01-20"))
        self.assertFalse(bank.answer(self.conn, charge, "failed", "2026-01-21"))
