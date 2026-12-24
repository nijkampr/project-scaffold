import unittest

import helpers
from ledger_service.exports import bookkeeping


def entry(ident, *amounts):
    accounts = ("cash", "merchant:a", "fee:platform")
    return {"entry_id": ident, "lines": list(zip(accounts, amounts))}


def refusal(*entries):
    try:
        bookkeeping.journal(list(entries), "2026-04-01")
    except ValueError as exc:
        return str(exc)
    return None


def row(side, account, amount):
    return "%s %-24s %12d" % (side, account, amount)


class Journal(unittest.TestCase):
    def test_f_an_unbalanced_entry_stops_it(self):
        self.assertEqual((refusal(entry("en-1", 500, -500), entry("en-2", 500, -450, -49)),
                          refusal(entry("en-3", 100))), ("unbalanced en-2", "unbalanced en-3"))

    def test_f_a_good_journal_is_as_before(self):
        got = bookkeeping.journal([entry("en-1", 500, -450, -50), entry("en-2", -70, 70)], "2026-04-01")
        self.assertEqual(got, "\n".join([
            "JOURNAL 2026-04-01 en-1", row("D", "cash", 500), row("C", "fee:platform", 50),
            row("C", "merchant:a", 450), "", "JOURNAL 2026-04-01 en-2", row("D", "merchant:a", 70),
            row("C", "cash", 70), "", "TOTAL 570"]) + "\n")

    def test_r_money(self):
        big = 9007199254740993
        got = bookkeeping.journal([entry("en-1", big, 1 - big, -1)], "2026-04-01")
        self.assertEqual((got.split("\n")[-2], refusal(entry("en-2", big, 1 - big))), ("TOTAL %d" % big,
                                                                                      "unbalanced en-2"))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
