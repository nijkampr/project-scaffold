import unittest

from checkout_api.swap_moves import run, store

TIMES = {"utr": "22:00"}


class SwapMovesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO areas (prefix, zone, hall) VALUES ('3511', 'A', 'utr')")
        self.conn.execute("INSERT INTO areas (prefix, zone, hall) VALUES ('3512', 'B', 'utr')")
        self.conn.execute("INSERT INTO orders VALUES ('SO-1', '2026-01-22', '3511AB-1', 'A', 'utr', '3511AB-1', 'A', 'utr', 150, "
                          "'2026-01-19T10:00:00Z', NULL)")

    def change(self, msg, door, got):
        run.receive(self.conn, {"msg": msg, "order": "SO-1", "door": door, "asked_at": got, "got_at": got})
        run.apply(self.conn, got, TIMES)

    def test_a_change_moves_the_order(self):
        self.change("SW-1", "3512AB-4", "2026-01-20T10:00:00Z")
        self.assertEqual(tuple(self.conn.execute("SELECT door, zone FROM orders").fetchone()), ("3512AB-4", "B"))

    def test_a_change_after_the_list_is_late(self):
        self.change("SW-1", "3512AB-4", "2026-01-21T22:30:00Z")
        self.assertEqual(self.conn.execute("SELECT state FROM moves").fetchone()[0], "late")
        self.assertEqual(self.conn.execute("SELECT door FROM orders").fetchone()[0], "3511AB-1")


if __name__ == "__main__":
    unittest.main()
