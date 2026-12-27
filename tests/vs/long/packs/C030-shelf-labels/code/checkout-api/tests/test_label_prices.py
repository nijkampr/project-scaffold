import unittest

from checkout_api.label_prices import entry, store


class PriceListTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def change(self, ident, **more):
        message = {"id": ident, "sku": "SK-1", "name": "oat milk", "per": "piece", "cents": 189, "starts": "2026-01-20T00:00:00Z",
                   "entered": "2026-01-19T10:00:00Z", "buyer": "Imke"}
        message.update(more)
        return entry.take(self.conn, message)

    def test_a_change_that_comes_twice_is_kept_once(self):
        self.assertTrue(self.change("PH-1"))
        self.assertFalse(self.change("PH-1"))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM changes").fetchone()[0], 1)

    def test_one_piece_has_no_multi_buy(self):
        self.change("PH-1")
        row = self.conn.execute("SELECT multi, multi_cents, state FROM changes").fetchone()
        self.assertEqual(tuple(row), (1, None, "ok"))


if __name__ == "__main__":
    unittest.main()
