from _support import ShopCase

from shop import api


class InventoryTests(ShopCase):

    def test_sales_and_returns_move_stock(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("return", order, "1", "1", "--date", "2026-03-06")
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        stock = {row["sku"]: row["on_hand"] for row in api.stock_value_rows(conn)}
        self.assertEqual(stock, {"MUG": 0, "TEA": -3})
        short = api.reorder_rows(conn, api.load_config(self.config))
        self.assertEqual([row["sku"] for row in short], ["MUG", "TEA"])
