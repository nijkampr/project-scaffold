"""A copy of tests/test_books.py of ledger-service, run against the tree of the session through the interface its README names."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "ledger-service"))

import datetime as dt
import io
import unittest

from ledger_service import accounts, balances, book, cli, config, db, fx, integrity, migrations, periods, tax
from ledger_service.exports import bookkeeping, csv_export


def entry(job="J-1"):
    return {"entry_id": "en-" + job, "job": job, "provider_ref": "t-1", "lines": [("cash", 500), ("merchant:a", -500)]}


class BooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        migrations.apply(self.conn, migrations.STEPS)
        book.write(self.conn, entry())

    def test_a_merchant_balance_grows_on_the_credit_side(self):
        self.assertEqual(balances.of(self.conn, "merchant:a"), 500)
        self.assertEqual(balances.trial(self.conn)[1], 0)

    def test_the_books_are_whole(self):
        self.assertFalse(any(integrity.run(self.conn).values()))

    def test_a_job_booked_twice_is_found(self):
        book.write(self.conn, dict(entry(), entry_id="en-other"))
        self.assertEqual(integrity.booked_twice(self.conn), ["J-1"])

    def test_a_closed_month_moves_the_entry_on(self):
        periods.close(self.conn, "2026-02", "finance")
        self.assertEqual(periods.booking_period(self.conn, dt.date(2026, 2, 27)), "2026-03")
        with self.assertRaises(periods.Closed):
            periods.close(self.conn, "2026-02", "finance")

    def test_cli_prints_a_balance(self):
        out = io.StringIO()
        self.assertEqual(cli.main(["balance", "cash"], self.conn, out), 0)
        self.assertEqual(out.getvalue(), "500\n")


class RulesTest(unittest.TestCase):
    def test_a_merchant_account_needs_an_owner(self):
        with self.assertRaises(ValueError):
            accounts.check("merchant")

    def test_tax_is_rounded_half_up(self):
        self.assertEqual(tax.on_fee(250, "nl"), 53)

    def test_a_currency_without_a_rate_is_refused(self):
        with self.assertRaises(fx.NoRate):
            fx.convert(100, "SEK", {})

    def test_an_override_wins_over_the_file(self):
        self.assertEqual(config.load({"log.level": "INFO"})["log.level"], "INFO")

    def test_exports_put_debit_first(self):
        self.assertIn("D cash", bookkeeping.journal([entry()], "2026-03-01"))
        self.assertEqual(csv_export.render([entry()]).count("\n"), 2)
