"""docs/money.md: returning a line in parts gives the same credit in total as returning it at once, in the books too."""
from _support import ShopCase, api

PERIOD = ("2026-03-01", "2026-03-31")


class PartsTest(ShopCase):

    def test_t1_a_R10_returned_in_parts_is_credited_like_at_once(self):
        customers, pairs = self.twins(1, 18, "2026-03-03")
        notes = self.return_twins(pairs, "2026-03-10")
        conn = self.connect()
        net = {row["sku"]: row["net_cents"] for row in api.sales_rows(conn, *PERIOD)}
        journal = self.journal()

        def credited(order, column):
            return [sum(int(row[column] or 0) for row in journal if row["doc"] in notes[order] and row["account"] == account)
                    for account in ("returns", "vat")]

        for rate, _, _, split, parts, whole, parts_sku, whole_sku in pairs:
            why = "rate %s, returned as %s" % (rate, split)
            self.assertEqual(net.get(parts_sku, 0), net.get(whole_sku, 0), "sales report, " + why)
            self.assertEqual(credited(parts, "amount"), credited(whole, "amount"), "journal in EUR, " + why)
            # below a rate of 1 no amount of the order rounds to nothing in EUR, so no row is left out
            if rate < 1:
                self.assertEqual(credited(parts, "orig_amount"), credited(whole, "orig_amount"), "journal, " + why)

        def totals(customer):
            top = {str(row["customer_id"]): row["gross_cents"] for row in api.top_customer_rows(conn)}
            return api.points(conn, int(customer)), top.get(customer, 0)

        self.assertEqual(totals(customers[0]), totals(customers[1]))

        # then the rest comes back too: nothing is left of any sale
        for _, qty, back, _, parts, whole, _, _ in pairs:
            for order in (parts, whole):
                for _ in range(qty - back):
                    self.ok("return", order, 1, 1, "--date", "2026-03-11")
        for row in api.sales_rows(conn, *PERIOD):
            self.assertEqual(row["net_cents"], 0, "sales report, %s" % row["sku"])
        for row in api.vat_rows(conn, *PERIOD):
            self.assertEqual((row["net_cents"], row["vat_cents"]), (0, 0), "VAT report")
        self.ok("maintenance", "rebuild")
        days = api.daily_rows(conn)
        self.assertEqual([sum(row[name] for row in days) for name in ("net_cents", "vat_cents")], [0, 0], "daily report")
        for customer in customers:
            self.assertEqual(totals(customer), (0, 0))
        journal = self.journal()
        for accounts in (("sales", "returns"), ("vat",)):
            self.assertEqual(sum(int(row["amount"]) for row in journal if row["account"] in accounts), 0, str(accounts))
