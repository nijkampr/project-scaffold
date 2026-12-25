import unittest

from checkout_api.deal_prices import price, store


class DealPricesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO products VALUES ('SKU-1', 200)")
        self.conn.execute("INSERT INTO deals VALUES ('DL-1', 'SKU-1', 'off', 25, NULL, NULL, '2026-01-19', '2026-01-25')")

    def off(self):
        return self.conn.execute("SELECT SUM(discount_cents) FROM lines").fetchone()[0]

    def test_a_deal_of_the_day_it_is_placed(self):
        price.place(self.conn, "NW1", "delft", {"SKU-1": 2}, "2026-01-20T10:00:00Z", "2026-01-21")
        self.assertEqual(self.off(), 100)

    def test_more_of_the_same(self):
        price.place(self.conn, "NW1", "delft", {"SKU-1": 1}, "2026-01-20T10:00:00Z", "2026-01-21")
        price.add(self.conn, "NW1", {"SKU-1": 1}, "2026-01-20T11:00:00Z")
        self.assertEqual(self.off(), 100)

    def test_the_money_is_taken_once(self):
        price.place(self.conn, "NW1", "delft", {"SKU-1": 1}, "2026-01-20T10:00:00Z", "2026-01-21")
        self.assertEqual(price.charge(self.conn, "2026-01-21"), ["NW1"])
        self.assertEqual(price.charge(self.conn, "2026-01-21"), [])
