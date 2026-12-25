import unittest

from ledger_service.loyal_books import book, statement, store


class LoyalBooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def grant(self, ref, points, cents=5000, base=None, day="2026-01-20", shop="delft"):
        book.take(self.conn, {"ref": ref, "order": "TY1", "shop": shop, "cents": cents, "points": points,
                              "base": points if base is None else base, "day": day})

    def booked(self):
        return [(r["ref"], r["shop"], r["cents"]) for r in self.conn.execute("SELECT * FROM entries ORDER BY id")]

    def test_a_shop_pays_a_cent_per_euro(self):
        self.grant("GR-1", 30)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(self.booked(), [("GR-1", "delft", 50)])

    def test_a_grant_that_comes_twice_is_booked_once(self):
        self.grant("GR-1", 30)
        self.grant("GR-1", 30)
        self.assertEqual(len(book.run(self.conn, "2026-01-21")), 1)
        self.assertEqual(book.run(self.conn, "2026-01-22"), [])

    def test_a_statement_per_shop(self):
        self.grant("GR-1", 30)
        self.grant("GR-2", 12, shop="assen")
        book.run(self.conn, "2026-01-21")
        self.assertEqual(statement.close(self.conn, "2026-01-26"), ["ST-assen-20260119", "ST-delft-20260119"])
        self.assertEqual(statement.close(self.conn, "2026-01-26"), [])


if __name__ == "__main__":
    unittest.main()
