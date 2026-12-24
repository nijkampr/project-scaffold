"""docs/accounting.md: the rows of one document add up to zero, in EUR and in the currency of the document."""
from _support import ShopCase, api

# the rows a document has when none of them is nothing
ACCOUNTS = {"INV": {"receivable", "sales", "vat"}, "PAY": {"bank", "receivable"}, "CN-": {"returns", "vat", "receivable"}}


class BalanceTest(ShopCase):

    def test_t1_a_R11_every_document_of_the_journal_adds_up_to_zero(self):
        _, pairs = self.twins(2, 18, "2026-03-03")
        rates = {}
        notes = self.return_twins(pairs, "2026-03-10")
        for case, (rate, _, _, _, parts, whole, _, _) in enumerate(pairs):
            for order in (parts, whole):
                rates["INV-%06d" % int(order)] = rate
                rates.update({doc: rate for doc in notes[order]})
                due = api.open_amount(self.connect(), int(order))
                if due:
                    paid = 1 + case * 7 % due
                    for cents in (paid, due - paid):
                        if cents:
                            self.ok("pay", order, "%d.%02d" % divmod(cents, 100), "--date", "2026-03-12")
        docs = {}
        for row in self.journal():
            docs.setdefault(row["doc"], []).append(row)
        for doc, rows in sorted(docs.items()):
            self.assertEqual(sum(int(row["amount"]) for row in rows), 0, "%s in EUR: %r" % (doc, rows))
            # A row that is nothing in EUR may be left out; at a rate below 1 there is no such row with an amount.
            whole = {row["account"] for row in rows} == ACCOUNTS[doc[:3]]
            if whole or rates.get(doc, 9) < 1:
                self.assertEqual(sum(int(row["orig_amount"] or 0) for row in rows), 0, "%s: %r" % (doc, rows))
