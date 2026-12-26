import unittest

from ledger_service.plan_books import book, store


class Books(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def come_in(self, charge="PG-1", cents=600, day="2026-01-05"):
        self.conn.execute("INSERT INTO incoming VALUES (?, 'MB-1', ?, ?, 30, ?)", (charge, cents, day, day))

    def total(self):
        return self.conn.execute("SELECT COALESCE(SUM(cents), 0) FROM entries").fetchone()[0]

    def test_a_charge_that_was_given_back_earns_nothing(self):
        self.come_in()
        book.run(self.conn, "2026-03-01")
        book.stop(self.conn, "PG-1", "2026-01-05")
        self.assertEqual(self.total(), 0)
