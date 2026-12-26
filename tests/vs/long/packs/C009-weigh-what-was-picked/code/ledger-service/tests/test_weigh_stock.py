import unittest

from ledger_service.weigh_stock import count, store


class Stock(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def moved(self, ref, grams, hall="utrecht"):
        self.conn.execute("INSERT INTO movements (ref, hall, grams, at) VALUES (?, ?, ?, '2026-01-20T09:00:00Z')",
                          (ref, hall, grams))

    def test_each_movement_counts_once(self):
        self.moved("WM-1", 500)
        self.assertEqual(count.run(self.conn, "2026-01-20"), {"utrecht": 500})
        self.assertEqual(count.run(self.conn, "2026-01-21"), {})

    def test_a_difference_counts_the_night_after(self):
        self.moved("WM-1", 500)
        count.run(self.conn, "2026-01-20")
        self.moved("WM-1", -50)
        self.assertEqual(count.run(self.conn, "2026-01-21"), {"utrecht": -50})


if __name__ == "__main__":
    unittest.main()
