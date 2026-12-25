import unittest

from ledger_service.route_costs import book, statement, store


class CostsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def came_in(self, ref, round_id, cents, shops=(("delft", 3),)):
        for shop, stops in shops:
            self.conn.execute("INSERT OR IGNORE INTO loads VALUES (?, ?, ?)", (round_id, shop, stops))
        self.conn.execute("INSERT INTO incoming VALUES (?, ?, ?, '2026-01-20')", (ref, round_id, cents))

    def booked(self):
        return [tuple(r) for r in self.conn.execute("SELECT shop, ref, cents FROM entries ORDER BY id")]

    def test_a_shop_pays_for_its_stops(self):
        self.came_in("PL-1", "RD-1", 2000)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(self.booked(), [("delft", "PL-1", 480)])

    def test_once(self):
        self.came_in("PL-1", "RD-1", 2000)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(book.run(self.conn, "2026-01-22"), [])

    def test_a_statement_per_shop(self):
        self.came_in("PL-1", "RD-1", 2000)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(len(statement.close(self.conn, "2026-01-26")), 1)
        self.assertEqual(statement.close(self.conn, "2026-01-26"), [])


if __name__ == "__main__":
    unittest.main()
