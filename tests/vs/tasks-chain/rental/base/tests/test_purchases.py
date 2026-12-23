import os

from helpers import ShopCase


class PurchaseTest(ShopCase):
    def order(self):
        self.supplier = self.ok("supplier", "add", "Boorland", "--lead-days", "3").strip()
        self.ok("part", "add", "BR", "Brushes", "--supplier", self.supplier, "--cost", "4.00", "--reorder", "1",
                "--size", "4")
        return self.ok("order", "fill", self.supplier, "--date", "2026-05-04").strip()

    def test_fill_orders_what_is_short_and_send_dates_it(self):
        order = self.order()
        self.assertIn("2026-05-07", self.ok("order", "send", order, "--date", "2026-05-04"))
        self.assertIn("EUR 16.00", self.ok("order", "list"))

    def test_a_part_delivery_leaves_the_order_open(self):
        order = self.order()
        self.ok("order", "send", order, "--date", "2026-05-04")
        self.assertIn("sent", self.ok("order", "receive", order, "BR", "3", "--date", "2026-05-07"))
        self.assertIn("complete", self.ok("order", "receive", order, "BR", "1", "--date", "2026-05-08"))
        self.assertIn("nothing to order", self.ok("part", "reorder"))

    def test_more_than_ordered_is_refused(self):
        order = self.order()
        self.ok("order", "send", order, "--date", "2026-05-04")
        code, _, err = self.run_shop("order", "receive", order, "BR", "5", "--date", "2026-05-07")
        self.assertEqual(code, 1)
        self.assertIn("more", err)

    def test_an_empty_order_is_not_sent(self):
        supplier = self.ok("supplier", "add", "Zaagman").strip()
        order = self.ok("order", "new", supplier, "--date", "2026-05-04").strip()
        self.assertEqual(self.run_shop("order", "send", order, "--date", "2026-05-04")[0], 1)

    def test_late_orders_and_the_sheet(self):
        order = self.order()
        self.ok("order", "send", order, "--date", "2026-05-04")
        self.assertIn("Boorland", self.ok("order", "late", "--date", "2026-05-20"))
        path = os.path.join(self.folder, "order.txt")
        self.ok("order", "show", order, "--file", path)
        with open(path, encoding="utf-8") as handle:
            self.assertIn("total: EUR 16.00", handle.read())
