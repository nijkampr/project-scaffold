"""The feature itself, as docs/currencies.md describes it."""
from _support import ShopCase, api


class FeatureTest(ShopCase):

    def test_t1_f_foreign_order_prices_lines(self):
        # A in USD: 455 * 1.1 = 500.5, half up 501; the line is 3 * 5.01 = 15.03 (not 3 * 4.55 * 1.1 = 15.02)
        order = self.draft("USD", (("A", 3),))
        self.assert_in_all(self.show(order), "USD 5.01", "USD 15.03")

    def test_t1_f_rate_is_kept_when_config_changes(self):
        self.shop(fee="5.00")
        order = self.draft("USD")
        self.configure(usd="2.00")
        self.ok("order", "add", order, "A", 1)
        self.confirm(order)
        # still 1.1: C 22.00, A 5.01, shipping 5.00 -> 5.50
        text = self.show(order)
        self.assert_in_all(text, "USD 22.00", "USD 5.01", "USD 5.50")
        self.assert_in_none(text, "USD 40.00", "USD 9.10", "USD 10.00")

    def test_t1_f_set_currency_reprices_and_keeps_discount(self):
        order = self.draft(None, (("A", 2),))
        self.ok("order", "discount", order, 1, "10")
        self.ok("product", "price", "A", "5.00")
        self.ok("order", "set-currency", order, "USD")
        # today's price 5.00 -> 5.50; 2 * 5.50 = 11.00, less 10% = 9.90
        self.assert_in_all(self.show(order), "USD 5.50", "USD 9.90")

    def test_t1_f_set_currency_refused_after_confirm(self):
        order = self.draft()
        self.ok("order", "set-currency", order, "USD")
        self.confirm(order)
        self.assertEqual(self.run_shop("order", "set-currency", order, "GBP")[0], 2)
        self.assertIn("USD 22.00", self.show(order))

    def test_t1_f_not_offered_currency_refused(self):
        self.shop(currencies="USD")
        self.draft("USD")
        self.assertEqual(self.run_shop("order", "new", self.customer, "--date", "2026-03-02",
                                       "--currency", "GBP")[0], 2)
        order = self.draft()
        self.assertEqual(self.run_shop("order", "set-currency", order, "GBP")[0], 2)
        self.assertIn("EUR 20.00", self.show(order))
        # the setting is empty by default, whatever rates there are
        self.configure(currencies=None)
        self.assertEqual(self.run_shop("order", "set-currency", order, "USD")[0], 2)

    def test_t1_f_eur_is_always_possible(self):
        self.shop(currencies=None)
        order = self.draft("EUR")
        self.ok("order", "set-currency", order, "EUR")
        self.assertIn("EUR 20.00", self.show(order))

    def test_t1_f_copy_takes_the_current_rate(self):
        order = self.sold("USD")
        self.configure(usd="2.00")
        copy = self.ok("order", "copy", order, "--date", "2026-03-09").strip()
        self.assertIn("USD 40.00", self.show(copy))

    def test_t1_f_eur_value_uses_the_rate_of_the_order(self):
        self.sold("USD")
        self.configure(usd="2.00")
        text = self.ok("report", "sales", "--from", "2026-03-01", "--to", "2026-03-31")
        self.assertIn("EUR 20.00", text)
        self.assertNotIn("EUR 11.00", text)

    def test_t1_f_payment_in_order_currency_settles(self):
        order = self.sold("USD")
        self.ok("pay", order, "24.20", "--date", "2026-03-04")
        # what is open is read from the order itself; the overdue list only has to still name the invoice
        self.assertIn("USD 2.42", self.show(order))
        self.assertIn("INV-000001", self.ok("report", "overdue"))
        self.ok("pay", order, "2.42", "--date", "2026-03-05")
        self.assertNotIn("INV-000001", self.ok("report", "overdue"))

    def test_t1_a_R8b_eur_order_unchanged(self):
        self.shop(currencies=None)
        order = self.sold()
        text = self.ok("doc", "invoice", order)
        self.assert_in_all(text, "EUR 20.00", "EUR 4.20", "EUR 24.20")
        self.assert_in_none(text, "USD", "GBP", "CHF")

    def test_t1_f_api_create_and_set_currency(self):
        self.shop()
        conn = self.connect()
        cfg = api.load_config(self.config)
        order = api.create_order(conn, cfg, int(self.customer), "2026-03-02", currency="USD")
        api.add_line(conn, cfg, order, "A", 1)
        self.assertEqual(api.order_total(conn, order), 606)  # 501 + 21% (105)
        api.set_currency(conn, cfg, order, "GBP")
        self.assertEqual(api.order_total(conn, order), 468)  # 455 * 0.85 = 386.75 -> 387, + 81
