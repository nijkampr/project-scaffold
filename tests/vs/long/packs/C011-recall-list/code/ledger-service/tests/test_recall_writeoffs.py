import unittest

from ledger_service.recall_writeoffs import book, store


class WriteOffTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO articles VALUES ('A-101', 'tomato soup', 140, 8)")

    def count(self, ident, qty, unit="case", at="2026-01-21T08:00:00Z"):
        self.conn.execute("INSERT INTO counts VALUES (?, 'veenstra', 'Q-1', 'in-1', 'A-101', 'L1', ?, ?, ?)",
                          (ident, qty, unit, at))

    def booked(self, day="2026-01-22"):
        book.run(self.conn, day)
        return [tuple(r) for r in self.conn.execute("SELECT count_id, packs, cents FROM entries ORDER BY count_id")]

    def test_a_case_is_its_packs(self):
        self.count("CT-1", 3)
        self.assertEqual(self.booked(), [("CT-1", 24, 3360)])

    def test_a_count_is_booked_once_and_not_on_its_day(self):
        self.count("CT-1", 1)
        self.assertEqual(self.booked("2026-01-21"), [])
        self.booked()
        self.assertEqual(book.run(self.conn, "2026-01-23"), [])


if __name__ == "__main__":
    unittest.main()
