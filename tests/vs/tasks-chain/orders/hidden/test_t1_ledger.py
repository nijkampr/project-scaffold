"""docs/accounting.md: the journal is in EUR and keeps the original currency and amount."""
from _support import ShopCase


class LedgerTest(ShopCase):

    def test_t1_f_ledger_amounts_are_eur(self):
        self.sold("USD")
        rows = self.ledger()
        for account, amount in (("receivable", "2420"), ("sales", "-2000"), ("vat", "-420")):
            self.assertEqual(rows["INV-000001", account]["amount"], amount, account)

    def test_t1_f_ledger_carries_original_currency(self):
        self.sold("USD")
        self.sold()
        rows = self.ledger()
        for account, amount in (("receivable", "2662"), ("sales", "-2200"), ("vat", "-462")):
            row = rows["INV-000001", account]
            self.assertEqual((row["orig_currency"], row["orig_amount"]), ("USD", amount), account)
            row = rows["INV-000002", account]
            self.assertEqual((row["orig_currency"], row["orig_amount"]), ("", ""), account)

    def test_t1_f_ledger_payment_and_credit_note_carry_original(self):
        order = self.sold("USD", (("C", 2),))
        self.ok("pay", order, "11.00", "--date", "2026-03-04")
        self.ok("return", order, 1, 1, "--date", "2026-03-10")
        rows = self.ledger()
        expected = (("PAY-000001", "bank", "1000", "1100"), ("PAY-000001", "receivable", "-1000", "-1100"),
                    ("CN-000001", "returns", "2000", "2200"), ("CN-000001", "vat", "420", "462"),
                    ("CN-000001", "receivable", "-2420", "-2662"))
        for doc, account, amount, original in expected:
            row = rows[doc, account]
            self.assertEqual((row["amount"], row["orig_currency"], row["orig_amount"]),
                             (amount, "USD", original), "%s %s" % (doc, account))
