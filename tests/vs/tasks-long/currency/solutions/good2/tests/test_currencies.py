"""Orders in another currency, as docs/currencies.md describes them.

The rate of GBP (0.85) is chosen so that rounding shows: TEA at EUR 12.50 is
GBP 10.63, which converts back to EUR 12.51.
"""
import csv
import json

from _support import CONFIG, ShopCase

from shop import api

SALES = CONFIG + """GBP = 0.85
CHF = 0.95

[sales]
currencies = USD, GBP
"""


class CurrencyCase(ShopCase):

    def setUp(self):
        super().setUp()
        self.write_config(SALES)

    def connect(self):
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        return conn

    def cfg(self):
        return api.load_config(self.config)

    def foreign(self, code="GBP", lines=(("TEA", 4),), date="2026-03-02"):
        order = self.run_ok("order", "new", self.customer, "--date", date,
                            "--currency", code).strip()
        for sku, qty in lines:
            self.run_ok("order", "add", order, sku, str(qty))
        return order

    def sold(self, code="GBP", lines=(("TEA", 4),), date="2026-03-03"):
        order = self.foreign(code, lines)
        self.run_ok("order", "confirm", order, "--date", date)
        return order

    def ledger(self):
        self.run_ok("export", "ledger", self.path("ledger.csv"))
        with open(self.path("ledger.csv"), newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))

    def refused(self, *arguments):
        code, _, err = self.run_shop(*arguments)
        self.assertEqual(code, 2, "%s was not refused" % " ".join(arguments))
        return err


class SettingTests(CurrencyCase):

    def test_a_currency_without_a_rate_stops_every_command(self):
        self.write_config("[sales]\ncurrencies = USD\n")
        self.assertIn("sales.currencies", self.refused("report", "daily"))

    def test_bad_lists_are_refused(self):
        for value in ("usd", "US", "USD,", "USD GBP"):
            self.write_config("[sales]\ncurrencies = %s\n[fx]\nUSD = 1.1\n" % value)
            self.assertIn("sales.currencies", self.refused("report", "daily"), value)

    def test_nothing_is_offered_by_default(self):
        self.write_config(CONFIG)
        err = self.refused("order", "new", self.customer, "--date", "2026-03-02",
                           "--currency", "USD")
        self.assertIn("not offered", err)
        self.run_ok("order", "new", self.customer, "--date", "2026-03-02", "--currency", "EUR")

    def test_a_rate_alone_does_not_offer_a_currency(self):
        for code in ("CHF", "XXX", "usd", ""):
            self.refused("order", "new", self.customer, "--date", "2026-03-02",
                         "--currency", code)
        self.assertEqual(self.run_ok("order", "list").strip(), "No orders.")


class PriceTests(CurrencyCase):

    def test_lines_are_converted_unit_by_unit(self):
        order = self.foreign()
        text = self.run_ok("order", "show", order)
        self.assertIn("4 x GBP 10.63  net GBP 42.52", text)
        self.assertIn("VAT: GBP 8.93", text)
        self.assertIn("Total: GBP 51.45", text)
        self.assertNotIn("EUR", text)

    def test_the_rate_is_kept(self):
        order = self.foreign()
        self.write_config(SALES.replace("GBP = 0.85", "GBP = 2"))
        self.run_ok("order", "add", order, "TEA", "1")
        self.assertIn("1 x GBP 10.63", self.run_ok("order", "show", order))
        data = api.order(self.connect(), int(order))
        self.assertEqual((data["currency"], data["fx_ppm"]), ("GBP", 850000))

    def test_a_eur_order_has_rate_one(self):
        data = api.order(self.connect(), int(self.draft()))
        self.assertEqual((data["currency"], data["fx_ppm"]), ("EUR", 1000000))

    def test_set_currency_prices_again_and_keeps_discounts(self):
        order = self.draft((("TEA", 4),))
        self.run_ok("order", "discount", order, "1", "10")
        self.run_ok("product", "price", "TEA", "20.00")
        self.run_ok("order", "set-currency", order, "USD")
        self.assertIn("4 x USD 22.00  less 10%  net USD 79.20",
                      self.run_ok("order", "show", order))
        self.run_ok("order", "set-currency", order, "EUR")
        self.assertIn("4 x EUR 20.00", self.run_ok("order", "show", order))
        audit = self.run_ok("audit", "show", order)
        self.assertIn("set-currency currency=USD fx_ppm=1100000", audit)
        self.assertIn("set-currency line=1 unit_cents=2200 currency=USD", audit)

    def test_set_currency_only_on_a_draft_and_only_when_offered(self):
        order = self.foreign()
        self.assertIn("not offered", self.refused("order", "set-currency", order, "CHF"))
        self.run_ok("order", "confirm", order, "--date", "2026-03-03")
        self.assertIn("draft", self.refused("order", "set-currency", order, "EUR"))

    def test_api_signatures(self):
        conn = self.connect()
        order = api.create_order(conn, self.cfg(), 1, "2026-03-02", currency="USD")
        api.add_line(conn, self.cfg(), order, "TEA", 1)
        self.assertEqual(api.order(conn, order)["lines"][0]["unit_cents"], 1375)
        api.set_currency(conn, self.cfg(), order, "GBP")
        self.assertEqual(api.order(conn, order)["lines"][0]["unit_cents"], 1063)

    def test_a_copy_keeps_the_currency_at_todays_rate(self):
        order = self.sold()
        self.write_config(SALES.replace("GBP = 0.85", "GBP = 2"))
        copy = self.run_ok("order", "copy", order, "--date", "2026-04-01").strip()
        data = api.order(self.connect(), int(copy))
        self.assertEqual((data["currency"], data["fx_ppm"]), ("GBP", 2000000))
        self.assertEqual(data["lines"][0]["unit_cents"], 2500)
        self.write_config(SALES.replace("USD, GBP", "USD"))
        self.assertIn("not offered", self.refused("order", "copy", order, "--date", "2026-04-01"))

    def test_audit_names_the_currency(self):
        order = self.sold()
        self.run_ok("pay", order, "1.00", "--date", "2026-03-04")
        self.run_ok("return", order, "1", "1", "--date", "2026-03-05")
        audit = self.run_ok("audit", "show", order).splitlines()
        for action in ("create", "add-line", "payment", "return"):
            found = [line for line in audit if line.split()[1] == action]
            self.assertTrue(found, action)
            for line in found:
                self.assertIn("currency=GBP", line)


class ShippingAndLimitTests(CurrencyCase):

    def test_the_fee_is_converted(self):
        order = self.sold()
        self.assertIn("1 x GBP 4.25", self.run_ok("order", "show", order))

    def test_free_shipping_goes_by_the_eur_value(self):
        order = self.sold("USD", (("TEA", 8),))  # USD 110.00 is EUR 100.00, not above
        self.assertIn("1 x USD 5.50", self.run_ok("order", "show", order))
        other = self.sold("GBP", (("TEA", 8),))  # GBP 85.04 is EUR 100.05
        self.assertNotIn("Shipping", self.run_ok("order", "show", other))

    def test_the_credit_limit_is_in_eur(self):
        self.run_ok("customer", "edit", self.customer, "--limit", "60.00")
        order = self.foreign()  # GBP 56.59 with shipping, EUR 66.58
        err = self.refused("order", "confirm", order, "--date", "2026-03-03")
        self.assertIn("EUR 60.00", err)
        self.assertIn("EUR 66.58", err)
        self.assertNotIn("Shipping", self.run_ok("order", "show", order))

    def test_open_foreign_orders_count_in_eur(self):
        self.sold()
        self.run_ok("customer", "edit", self.customer, "--limit", "80.00")
        order = self.draft((("TEA", 1),))  # EUR 21.18 on top of EUR 66.58
        self.assertIn("EUR 87.76",
                      self.refused("order", "confirm", order, "--date", "2026-03-03"))


class DocumentTests(CurrencyCase):

    def test_documents_name_the_currency_of_the_order(self):
        order = self.sold()
        self.run_ok("pay", order, "10.00", "--date", "2026-03-04")
        self.run_ok("return", order, "1", "1", "--date", "2026-03-05")
        for arguments in (("invoice", order), ("confirmation", order), ("reminder", order),
                          ("creditnote", "1")):
            text = self.run_ok("doc", *arguments)
            self.assertIn("GBP ", text, arguments)
            self.assertNotIn("EUR", text, arguments)

    def test_payments_are_in_the_currency_of_the_order(self):
        order = self.sold()  # GBP 56.59
        self.assertIn("GBP 56.59", self.refused("pay", order, "56.60", "--date", "2026-03-04"))
        out = self.run_ok("pay", order, "56.59", "--date", "2026-03-04")
        self.assertEqual(out.strip(), "open GBP 0.00")

    def test_statement_rows_are_foreign_and_sums_are_eur(self):
        self.sold()
        self.confirmed((("TEA", 10),))
        text = self.run_ok("doc", "statement", self.customer)
        self.assertIn("GBP 56.59", text)
        self.assertRegex(text, r"Invoiced: +EUR 217\.83")
        self.assertRegex(text, r"Total open: +EUR 217\.83")

    def test_a_paid_foreign_order_is_open_in_neither_currency(self):
        order = self.sold(lines=(("TEA", 1), ("TEA", 1), ("TEA", 1), ("MUG", 1)))
        total = api.order_total(self.connect(), int(order))
        self.run_ok("pay", order, "%d.%02d" % divmod(total, 100), "--date", "2026-03-04")
        self.assertRegex(self.run_ok("doc", "statement", self.customer),
                         r"Total open: +EUR 0\.00")
        self.assertEqual(self.run_ok("report", "aging").strip(), "Nothing open.")
        self.assertEqual(self.run_ok("report", "overdue").strip(), "Nothing open.")


class EurValueTests(CurrencyCase):

    def three_lines(self):
        """Three lines of GBP 10.63 net: EUR 12.51 each, 37.53 together."""
        return self.sold(lines=(("TEA", 1), ("TEA", 1), ("TEA", 1)))

    def test_reports_convert_each_line_before_adding(self):
        self.three_lines()
        sales = self.run_ok("report", "sales", "--from", "2026-03-01", "--to", "2026-03-31")
        self.assertIn("TEA  qty 3  net EUR 37.53", sales)
        self.assertIn("shipping  qty 1  net EUR 5.00", sales)
        self.assertIn("Total  net EUR 42.53  vat EUR 8.91  gross EUR 51.44", sales)
        vat = self.run_ok("report", "vat", "--from", "2026-03-01", "--to", "2026-03-31")
        self.assertIn("rate 21%  net EUR 42.53  vat EUR 8.91", vat)
        self.assertIn("net EUR 42.53  vat EUR 8.91  gross EUR 51.44",
                      self.run_ok("report", "daily"))
        self.assertIn("EUR 51.44", self.run_ok("report", "top-customers"))
        self.assertIn("total EUR 51.44", self.run_ok("report", "aging"))
        self.assertIn("open GBP 43.72", self.run_ok("report", "overdue"))
        self.assertEqual(api.overdue_rows(self.connect())[0]["currency"], "GBP")

    def test_points_are_counted_in_eur(self):
        self.sold(lines=(("TEA", 8),))  # GBP 85.04 is EUR 100.05
        self.assertEqual(self.run_ok("customer", "points", self.customer).strip(), "100")

    def test_returns_in_parts_take_off_what_was_put_on(self):
        order = self.sold(lines=(("TEA", 3),))  # GBP 31.89 is EUR 37.52, not 3 x 12.51
        for day in ("2026-03-04", "2026-03-05", "2026-03-06"):
            self.run_ok("return", order, "1", "1", "--date", day)
        sales = self.run_ok("report", "sales", "--from", "2026-03-01", "--to", "2026-03-31")
        self.assertIn("TEA  qty 0  net EUR 0.00", sales)
        self.assertEqual(self.run_ok("customer", "points", self.customer).strip(), "0")
        returns = [row for row in self.ledger() if row["account"] == "returns"]
        self.assertEqual([row["amount"] for row in returns], ["1251", "1250", "1251"])
        self.assertEqual([row["orig_amount"] for row in returns], ["1063"] * 3)
        self.assertEqual(self.run_ok("maintenance", "verify").strip(), "The books are fine.")

    def test_the_journal_is_in_eur_with_the_original(self):
        order = self.three_lines()
        self.run_ok("pay", order, "10.00", "--date", "2026-03-04")
        rows = self.ledger()
        self.assertEqual(
            [(r["account"], r["amount"], r["orig_currency"], r["orig_amount"]) for r in rows],
            [("receivable", "5144", "GBP", "4372"), ("sales", "-3753", "GBP", "-3189"),
             ("shipping", "-500", "GBP", "-425"), ("vat", "-891", "GBP", "-758"),
             ("bank", "1176", "GBP", "1000"), ("receivable", "-1176", "GBP", "-1000")])
        self.assertEqual(sum(int(row["amount"]) for row in rows), 0)

    def test_rebuild_and_cancel_agree_with_the_summary(self):
        order = self.three_lines()
        before = self.run_ok("report", "daily")
        self.assertEqual(self.run_ok("maintenance", "verify").strip(), "The books are fine.")
        self.run_ok("maintenance", "rebuild")
        self.assertEqual(self.run_ok("report", "daily"), before)
        self.run_ok("order", "cancel", order)
        self.assertEqual(self.run_ok("report", "daily").strip(), "No sales.")


class StorageTests(CurrencyCase):

    def test_exports_hold_currency_and_rate(self):
        order = self.sold()
        shown = self.run_ok("order", "show", order)
        daily = self.run_ok("report", "daily")
        self.run_ok("export", "csv", self.path("out"))
        with open(self.path("out/orders.csv"), newline="", encoding="utf-8") as handle:
            row = next(csv.DictReader(handle))
        self.assertEqual((row["currency"], row["fx_ppm"]), ("GBP", "850000"))
        self.run_ok("export", "json", self.path("all.json"))
        self.db = self.path("copy.db")
        self.run_ok("init")
        self.run_ok("import", "json", self.path("all.json"))
        self.assertEqual(self.run_ok("order", "show", order), shown)
        self.assertEqual(self.run_ok("report", "daily"), daily)

    def test_an_export_without_the_fields_imports_as_eur(self):
        self.draft()
        self.run_ok("export", "json", self.path("all.json"))
        content = json.loads(self.read("all.json"))
        for order in content["orders"]:
            del order["currency"], order["fx_ppm"]
        with open(self.path("old.json"), "w", encoding="utf-8") as handle:
            json.dump(content, handle)
        self.db = self.path("copy.db")
        self.run_ok("init")
        self.run_ok("import", "json", self.path("old.json"))
        data = api.order(self.connect(), 1)
        self.assertEqual((data["currency"], data["fx_ppm"]), ("EUR", 1000000))

    def test_an_older_database_is_upgraded_to_eur(self):
        import sqlite3

        from shop.db import migrations
        old = self.path("old.db")
        conn = sqlite3.connect(old)
        for number, _, statements in migrations.STEPS:
            if number <= 7:
                for statement in statements:
                    conn.execute(statement)
        conn.execute("INSERT INTO customers (id, name) VALUES (1, 'Old')")
        conn.execute("INSERT INTO orders (id, customer_id, status, date) "
                     "VALUES (1, 1, 'draft', '2026-01-01')")
        conn.execute("PRAGMA user_version = 7")
        conn.commit()
        conn.close()
        self.db = old
        data = api.order(self.connect(), 1)
        self.assertEqual((data["currency"], data["fx_ppm"]), ("EUR", 1000000))
