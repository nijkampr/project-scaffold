import json
import os
import unittest

import helpers
from checkout_api.providers import instant


def offered(market, *down):
    return tuple(instant.offered(market, {"instant.down": list(down)}))


def settings_file(name):
    path = os.path.join(helpers.repo("checkout-api"), "config", name)
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


class HideABank(unittest.TestCase):
    def test_f_nothing_down_offers_all(self):
        self.assertEqual((offered("nl"), offered("be")),
                         (("noordbank", "kadebank", "polderbank"), ("kadebank", "leiebank")))

    def test_f_the_others_stay(self):
        self.assertEqual((offered("nl", "kadebank"), offered("be", "kadebank"), offered("nl", "leiebank")),
                         (("noordbank", "polderbank"), ("leiebank",), ("noordbank", "kadebank", "polderbank")))

    def test_r_settings(self):
        base = settings_file("base.json")
        unknown = {key for env in ("dev", "staging", "prod") for key in settings_file("env/%s.json" % env)
                   if key not in base}
        self.assertEqual((base.get("instant.down"), unknown), ([], set()))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
