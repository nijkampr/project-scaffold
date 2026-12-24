import unittest

import helpers
from settlement_worker import bankfile


class FileNames(unittest.TestCase):
    def test_f_the_four_banks(self):
        found = [bankfile.file_name(bank, "2026-05-06", 12)
                 for bank in ("noordbank", "polderbank", "kadebank", "leiebank")]
        self.assertEqual(found, ["%s-20260506-12.txt" % code for code in ("NB", "PB", "KB", "LB")])

    def test_f_two_digits(self):
        self.assertEqual((bankfile.file_name("noordbank", "2026-05-06"),
                          bankfile.file_name("noordbank", "2026-05-06", 3)),
                         ("NB-20260506-01.txt", "NB-20260506-03.txt"))

    def test_f_an_unknown_bank(self):
        with self.assertRaises(ValueError):
            bankfile.file_name("foobank", "2026-05-06")

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
