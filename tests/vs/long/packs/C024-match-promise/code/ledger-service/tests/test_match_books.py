import unittest

from ledger_service.match_books import book, store


class MatchBooks(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def come(self, msg, ref, order, cents, kind="payback", shop="assen"):
        self.conn.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?, '2026-01-20')", (msg, ref, kind, shop, order, cents))

    def booked(self):
        return [tuple(r) for r in self.conn.execute("SELECT shop, kind, ref, cents FROM entries ORDER BY id")]

    def test_a_payback_and_a_write_off(self):
        self.come("MS-1", "MP-1", "TM1", 60)
        self.come("MS-2", "MP-1", "TM1", 20, kind="write-off")
        book.run(self.conn, "2026-01-21")
        self.assertEqual(self.booked(), [("assen", "payback", "MP-1", -60), ("assen", "write-off", "MP-1", 20)])

    def test_booked_once(self):
        self.come("MS-1", "MP-1", "TM1", 60)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(book.run(self.conn, "2026-01-22"), [])
