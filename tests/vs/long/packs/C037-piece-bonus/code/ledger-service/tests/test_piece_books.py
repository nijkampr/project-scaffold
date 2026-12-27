import unittest

from ledger_service.piece_books import statement, store


class Statements(unittest.TestCase):
    def setUp(self):
        self.conn, self.remit = store.connect(":memory:"), store.connect(":memory:")
        self.remit.execute("CREATE TABLE lines (id, picker, day, payee, cents)")
        self.remit.executemany("INSERT INTO lines VALUES (?, ?, ?, ?, ?)", [
            ("PL-1", "PK-1", "2026-01-19", "flexhand", 100), ("PL-2", "PK-2", "2026-01-24", "flexhand", 200),
            ("PL-3", "PK-3", "2026-01-20", "payroll", 400), ("PL-4", "PK-1", "2026-01-26", "flexhand", 800)])

    def test_the_week_before_the_day(self):
        statement.close(self.conn, self.remit, "2026-01-26")
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT agency, week, cents FROM statements")],
                         [("flexhand", "2026-01-19", 300)])

    def test_a_statement_is_made_once(self):
        statement.close(self.conn, self.remit, "2026-01-26")
        self.assertEqual(statement.close(self.conn, self.remit, "2026-01-27"), [])
