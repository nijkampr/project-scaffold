import unittest

from ledger_service.subst_books import book, statement, store


class SubstBooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def short(self, ident, packs=2, at="2026-01-20T09:00:00Z"):
        self.conn.execute("INSERT INTO shortages VALUES (?, 'GR100001', 'utr', 'veldkamp', 'yoghurt-1kg', ?, ?)",
                          (ident, packs, at))

    def booked(self):
        return [tuple(r) for r in self.conn.execute("SELECT pick, cents FROM entries ORDER BY pick")]

    def test_a_fee_per_pack(self):
        self.short("PK-1")
        book.run(self.conn, "2026-01-20", 30)
        book.run(self.conn, "2026-01-20", 30)
        self.assertEqual(self.booked(), [("PK-1", 60)])

    def test_a_waived_one_is_not_booked(self):
        self.short("PK-1")
        self.conn.execute("INSERT INTO waived VALUES ('PK-1', 'Noor Haddou', '2026-01-20')")
        self.assertEqual(book.run(self.conn, "2026-01-20", 30), [])

    def test_a_statement_per_supplier(self):
        self.short("PK-1")
        book.run(self.conn, "2026-01-20", 30)
        self.assertEqual(statement.close(self.conn, "2026-01-26"), ["SS-veldkamp-20260119"])


if __name__ == "__main__":
    unittest.main()
