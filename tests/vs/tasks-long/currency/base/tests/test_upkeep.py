from _support import ShopCase

from shop import api


class UpkeepTests(ShopCase):

    def connect(self):
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        return conn

    def test_verify_is_quiet_on_good_books(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("return", order, "1", "1", "--date", "2026-03-05")
        self.run_ok("order", "cancel", self.confirmed())
        self.assertEqual(self.run_ok("maintenance", "verify").strip(), "The books are fine.")

    def test_verify_finds_a_missing_stock_movement(self):
        order = self.confirmed((("TEA", 4),))
        self.connect().execute("DELETE FROM stock_movements")
        text = self.run_ok("maintenance", "verify")
        self.assertIn("order %s: the stock movements do not match the lines" % order, text)

    def test_verify_finds_a_price_without_history(self):
        self.connect().execute("UPDATE products SET price_cents = 999 WHERE sku = 'MUG'")
        self.assertIn("MUG", self.run_ok("maintenance", "verify"))

    def test_verify_finds_an_order_without_audit(self):
        order = self.draft()
        self.connect().execute("DELETE FROM audit")
        self.assertIn("order %s has no audit entry" % order,
                      self.run_ok("maintenance", "verify"))

    def test_purge_from_the_command_line(self):
        old = self.draft(date="2026-01-05")
        self.draft(date="2026-03-05")
        text = self.run_ok("maintenance", "purge", "--before", "2026-02-01")
        self.assertEqual(text.strip(), "cancelled 1 drafts: %s" % old)
        self.assertEqual(
            self.run_ok("maintenance", "purge", "--before", "2026-02-01").strip(),
            "cancelled 0 drafts")

    def test_stats_count_records(self):
        self.draft()
        text = self.run_ok("maintenance", "stats")
        self.assertIn("products  2", text)
        self.assertIn("orders  1", text)
        self.assertRegex(text, r"schema  [0-9]+")
