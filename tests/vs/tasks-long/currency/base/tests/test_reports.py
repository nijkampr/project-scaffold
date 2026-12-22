from _support import ShopCase

MARCH = ("--from", "2026-03-01", "--to", "2026-03-31")


class ReportTests(ShopCase):

    def test_sales(self):
        self.confirmed((("TEA", 4), ("MUG", 2)))
        text = self.run_ok("report", "sales", *MARCH)
        self.assertIn("TEA  qty 4  net EUR 50.00", text)
        self.assertIn("MUG  qty 2  net EUR 6.40", text)
        self.assertIn("shipping  qty 1  net EUR 5.00", text)

    def test_vat(self):
        self.confirmed((("TEA", 4),))
        text = self.run_ok("report", "vat", *MARCH)
        self.assertIn("rate 21%  net EUR 55.00  vat EUR 11.55", text)

    def test_top_customers_by_gross(self):
        self.confirmed((("MUG", 1),))
        self.customer = self.run_ok("customer", "add", "Big Buyer").strip()
        self.confirmed((("TEA", 20),))
        lines = self.run_ok("report", "top-customers").splitlines()
        self.assertIn("Big Buyer", lines[0])
        self.assertIn("Cafe Noord", lines[1])

    def test_daily_follows_returns_and_rebuild(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("return", order, "1", "1", "--date", "2026-03-10")
        before = self.run_ok("report", "daily")
        self.assertIn("2026-03-03  orders 1  net EUR 55.00", before)
        self.assertIn("2026-03-10  orders 0  net EUR -12.50", before)
        self.run_ok("maintenance", "rebuild")
        self.assertEqual(self.run_ok("report", "daily"), before)

    def test_aging(self):
        self.confirmed((("TEA", 4),))
        text = self.run_ok("report", "aging", "--date", "2026-04-20")
        self.assertIn("31-60 EUR 66.55", text)
        self.assertIn("total EUR 66.55", text)

    def test_vat_counts_a_credit_note_in_its_own_period(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("return", order, "1", "4", "--date", "2026-04-02")
        april = self.run_ok("report", "vat", "--from", "2026-04-01", "--to", "2026-04-30")
        self.assertIn("rate 21%  net EUR -50.00  vat EUR -10.50", april)
        march = self.run_ok("report", "vat", *MARCH)
        self.assertIn("rate 21%  net EUR 55.00", march)

    def test_drafts_are_not_counted(self):
        self.draft()
        self.assertEqual(self.run_ok("report", "top-customers").strip(), "No sales.")
        self.assertEqual(self.run_ok("report", "daily").strip(), "No sales.")
        self.assertEqual(self.run_ok("report", "aging").strip(), "Nothing open.")
