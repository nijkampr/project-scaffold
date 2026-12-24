import unittest

import helpers
from checkout_api import notifications
from checkout_api.carriers import bezorgbij, snelvoet


def sent(carrier, sequence):
    return notifications.tracking("o-1", "J-77", carrier, sequence)


class Tracking(unittest.TestCase):
    def test_f_the_message_names_the_order(self):
        got = sent(snelvoet, 42)
        self.assertEqual((got["template"], got["order"]), ("tracking", "o-1"))

    def test_f_each_carrier_formats_its_own(self):
        self.assertEqual((sent(snelvoet, 42)["code"], sent(bezorgbij, 42)["code"]),
                         ("SV0000000042", "BB-00000042-6"))

    def test_r_logline(self):
        heard = helpers.Heard("notify")
        try:
            sent(snelvoet, 42)
            lines = [r.getMessage() for r in heard.records]
        finally:
            heard.close()
        self.assertTrue(lines and all("job=J-77" in line for line in lines), lines)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
