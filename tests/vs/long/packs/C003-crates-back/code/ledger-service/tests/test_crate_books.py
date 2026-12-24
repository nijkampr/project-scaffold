import unittest

from ledger_service.crate_books import book, statement, store


class CrateBooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executemany("INSERT INTO points VALUES (?, ?, ?)", [("P-02", "delft", "Delft"), ("P-05", "breda", "Breda")])

    def come_in(self, ref, order_no, point, cents):
        self.conn.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, '2026-01-21')", (ref, order_no, point, cents))

    def booked(self):
        return [tuple(r) for r in self.conn.execute("SELECT shop, kind, ref, cents FROM entries WHERE kind != 'charge' "
                                                    "ORDER BY id")]

    def test_a_refund_is_booked_once(self):
        store.add(self.conn, "delft", "charge", "DP-1", "TC10000001", 500, "2026-01-12")
        self.come_in("RF-1", "TC10000001", "P-02", 500)
        book.run(self.conn, "2026-01-21")
        book.run(self.conn, "2026-01-22")
        self.assertEqual(self.booked(), [("delft", "refund", "RF-1", -500)])

    def test_a_statement_per_shop(self):
        store.add(self.conn, "delft", "charge", "DP-1", "TC10000001", 500, "2026-01-12")
        store.add(self.conn, "breda", "charge", "DP-2", "TC10000002", 250, "2026-01-18")
        store.add(self.conn, "breda", "charge", "DP-3", "TC10000003", 250, "2026-01-19")
        self.assertEqual([tuple(r) for r in statement.close(self.conn, "2026-01-19")], [("breda", 250), ("delft", 500)])


if __name__ == "__main__":
    unittest.main()
