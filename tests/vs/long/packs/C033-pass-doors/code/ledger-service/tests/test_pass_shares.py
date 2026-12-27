import unittest

from ledger_service.pass_shares import book, statement, store


class PassSharesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO holders VALUES ('PS-1', 'M-1')")

    def came(self, kind, order="TC1", member="M-1", pass_id="PS-1", fee=0, at="2026-01-20T10:00:00Z"):
        self.conn.execute("INSERT INTO incoming (kind, order_no, member, shop, pass_id, fee_cents, at) VALUES "
                          "(?, ?, ?, 'breda', ?, ?, ?)", (kind, order, member, pass_id, fee, at))

    def booked(self):
        return [(r["order_no"], r["kind"], r["cents"]) for r in self.conn.execute("SELECT * FROM entries ORDER BY id")]

    def test_a_free_delivery_gets_a_share_once(self):
        self.came("order")
        self.came("delivered")
        book.run(self.conn, "2026-01-21", 200)
        book.run(self.conn, "2026-01-22", 200)
        self.assertEqual(self.booked(), [("TC1", "share", 200)])
        self.assertEqual(self.conn.execute("SELECT cents FROM funds").fetchone()[0], 200)

    def test_a_fee_gets_no_share(self):
        self.came("order", fee=200, pass_id=None)
        self.came("delivered", fee=200, pass_id=None)
        self.assertEqual(book.run(self.conn, "2026-01-21", 200), [])

    def test_a_statement_per_shop(self):
        self.came("order")
        self.came("delivered")
        book.run(self.conn, "2026-01-21", 200)
        self.assertEqual(statement.close(self.conn, "2026-01-26"), ["PT-breda-20260119"])


if __name__ == "__main__":
    unittest.main()
