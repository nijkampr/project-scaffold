import unittest

from ledger_service.refer_costs import book, statement, store


class ReferCostsTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.grants = store.connect(":memory:"), store.sqlite3.connect(":memory:")
        self.grants.row_factory = store.sqlite3.Row
        self.addCleanup(self.conn.close)
        self.addCleanup(self.grants.close)
        self.grants.execute("CREATE TABLE grants (id TEXT, invite TEXT, account TEXT, side TEXT, cents INTEGER, order_no TEXT, "
                            "day TEXT, state TEXT)")

    def grant(self, number, invite, side, cents=750):
        self.grants.execute("INSERT INTO grants VALUES (?, ?, 'K-1', ?, ?, 'TR1', '2026-01-20', 'active')",
                            ("GR-%d" % number, invite, side, cents))

    def total(self):
        return self.conn.execute("SELECT SUM(cents) FROM entries").fetchone()[0]

    def test_both_sides_once(self):
        self.grant(1, "IV-1", "inviter")
        self.grant(2, "IV-1", "friend")
        book.run(self.conn, self.grants, "2026-01-21")
        book.run(self.conn, self.grants, "2026-01-22")
        self.assertEqual(self.total(), 1500)

    def test_a_statement_once(self):
        self.grant(1, "IV-1", "inviter")
        book.run(self.conn, self.grants, "2026-01-21")
        self.assertIsNotNone(statement.close(self.conn, "2026-01-26"))
        self.assertIsNone(statement.close(self.conn, "2026-01-26"))
