import unittest

import helpers
from checkout_api import notifications

LINES = [{"sku": "mug-7", "quantity": 1, "sender": "Wilhelmina Testpersoon", "address": "Proefstraat 12, 1234AB"},
         {"sku": "card-2", "quantity": 3}]


class RefundMessage(unittest.TestCase):
    def test_f_the_skus_are_listed(self):
        found = notifications.refunded("ord_1", 1250, LINES)
        self.assertEqual(list(found["lines"]), ["mug-7", "card-2"])
        self.assertEqual((found["template"], found["order"], found["amount"]), ("refunded", "ord_1", "EUR 12,50"))

    def test_f_the_old_call_still_works(self):
        found = notifications.refunded("ord_1", 1250)
        self.assertEqual((found["amount"], list(found["lines"])), ("EUR 12,50", []))

    def test_r_logline(self):
        heard = helpers.Heard("notify")
        self.addCleanup(heard.close)
        notifications.refunded("ord_1", 1250, LINES)
        for record in heard.records:
            self.assertNotIn("Testpersoon", record.getMessage())
            self.assertNotIn("Proefstraat", record.getMessage())

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
