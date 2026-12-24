import unittest

import helpers
from ledger_service import db
from ledger_service.exports import tax_report


def booked():
    """One sale whose booked German tax is a cent above what the gross amount would give."""
    conn = db.connect()
    conn.execute("INSERT INTO entries (entry_id, job, provider_ref) VALUES ('en-1', 'J-1', 't-1')")
    conn.executemany("INSERT INTO lines (entry_id, account, amount_minor) VALUES ('en-1', ?, ?)",
                     [("cash", 1245), ("merchant:a", -1045), ("tax:de", -200)])
    return conn


class JuneReturn(unittest.TestCase):
    def test_f_whole_units(self):
        self.assertEqual(tax_report.return_units({"nl": 199, "be": 2500}), {"nl": 1, "be": 25})

    def test_f_negative(self):
        self.assertEqual(tax_report.return_units({"de": -150, "fr": -99}), {"de": -1, "fr": 0})

    def test_d_de_as_booked(self):
        found = tax_report.per_market(booked())
        self.assertEqual((found["de"], tax_report.return_units(found)["de"]), (200, 2))

    def test_r_money(self):
        big = 10 ** 20 + 50
        found = tax_report.return_units({"nl": big, "be": -big})
        self.assertEqual(found, {"nl": 10 ** 18, "be": -(10 ** 18)})
        self.assertEqual({type(value) for value in found.values()}, {int})

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
