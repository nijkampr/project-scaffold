import unittest

from settlement_worker.loyal_expiry import run, store


class LoyalExpiryTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def lot(self, ident, day, added_on=None, kind="order", points=100, used=0):
        self.conn.execute("INSERT INTO lots VALUES (?, 'LA-1', ?, ?, ?, ?, ?)", (ident, kind, points, used, day, added_on or day))

    def lapsed(self, day):
        run.run(self.conn, day)
        return [(r["lot"], r["points"]) for r in self.conn.execute("SELECT * FROM lapses ORDER BY id")]

    def test_what_is_a_year_old_lapses(self):
        self.lot("LT-1", "2025-01-20", used=40)
        self.lot("LT-2", "2025-01-22")
        self.assertEqual(self.lapsed("2026-01-21"), [("LT-1", 60)])

    def test_it_lapses_once(self):
        self.lot("LT-1", "2025-01-01")
        self.lapsed("2026-01-20")
        self.assertEqual(run.run(self.conn, "2026-01-21"), [])


if __name__ == "__main__":
    unittest.main()
