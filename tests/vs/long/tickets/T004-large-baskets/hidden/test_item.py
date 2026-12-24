import unittest

import helpers
from checkout_api import basket, config
from checkout_api.gateway import router

FULL = 900 + 430 * basket.MAX_LINES + 200  # the provider's call about the longest basket we take


def status(size, environment="prod"):
    return router.handle("POST", "/v1/webhooks/provider", "x" * size, config.load(environment=environment), "r-1",
                         lambda *a: 200)


class LargeBaskets(unittest.TestCase):
    def test_f_the_webhook_of_a_full_basket_passes_in_prod(self):
        self.assertEqual(status(FULL), 200)

    def test_f_it_passes_in_every_environment(self):
        self.assertEqual((status(FULL, "dev"), status(FULL, "staging")), (200, 200))

    def test_f_a_huge_body_is_still_refused(self):
        self.assertEqual(status(2000000), 413)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
