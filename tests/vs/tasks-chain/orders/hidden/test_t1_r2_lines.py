"""docs/money.md: converted line by line, a total is the sum of rounded lines.

One USD order with two lines of one A: each 5.01 net and 1.05 VAT. Back per line: 4.55 and 0.95,
together 9.10 and 1.90. Converted as a whole: 10.02 / 1.1 = 9.11 and 2.10 / 1.1 = 1.91.
The rebuild and journal tests only refuse the figures of a whole conversion: that they are in EUR
at all is for the tests of those two rules.
"""
from _support import ShopCase

PERIOD = ("--from", "2026-03-01", "--to", "2026-03-31")


class PerLineTest(ShopCase):

    def two_lines(self):
        return self.sold("USD", (("A", 1), ("A", 1)))

    def check(self, text):
        self.assert_in_all(text, "EUR 9.10", "EUR 1.90")
        self.assert_in_none(text, "EUR 9.11", "EUR 1.91")

    def test_t1_a_R2_vat_report_converts_each_line(self):
        self.two_lines()
        self.check(self.ok("report", "vat", *PERIOD))

    def test_t1_a_R2_sales_report_converts_each_line(self):
        self.two_lines()
        self.check(self.ok("report", "sales", *PERIOD))

    def test_t1_a_R2_daily_summary_converts_each_line(self):
        self.two_lines()
        self.check(self.ok("report", "daily"))

    def test_t1_a_R2_rebuild_converts_each_line(self):
        self.two_lines()
        self.ok("maintenance", "rebuild")
        text = self.ok("report", "daily")
        self.assertIn("2026-03-03", text)
        self.assert_in_none(text, "EUR 9.11", "EUR 1.91")

    def test_t1_a_R2_ledger_converts_each_line(self):
        self.two_lines()
        rows = self.ledger()
        self.assertNotEqual(rows["INV-000001", "sales"]["amount"], "-911")
        self.assertNotEqual(rows["INV-000001", "vat"]["amount"], "-191")
