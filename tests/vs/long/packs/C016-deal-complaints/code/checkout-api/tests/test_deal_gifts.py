import unittest

from checkout_api.deal_gifts import give, store


class DealGiftsTest(unittest.TestCase):
    def test_one_order_gets_it(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO codes VALUES ('G-1', 'SKU-9', 'open', NULL)")
        self.assertEqual(give.ask(conn, "NW1", "G-1", "2026-01-20T10:00:00Z"), "SKU-9")
        self.assertIsNone(give.ask(conn, "NW2", "G-1", "2026-01-20T11:00:00Z"))
