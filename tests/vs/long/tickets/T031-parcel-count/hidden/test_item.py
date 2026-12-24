import unittest

import helpers
from checkout_api import notifications


def parcels(carrier, items):
    return notifications.shipped("o-1", carrier, items)["parcels"]


class ParcelCount(unittest.TestCase):
    def test_f_the_message_names_the_order_and_the_carrier(self):
        got = notifications.shipped("o-1", "kustpost", 3)
        self.assertEqual({k: got[k] for k in ("template", "order", "carrier", "parcels")},
                         {"template": "shipped", "order": "o-1", "carrier": "kustpost", "parcels": 1})

    def test_f_one_item_more_is_a_second_parcel(self):
        self.assertEqual((parcels("kustpost", 26), parcels("kustpost", 51)), (2, 3))

    def test_f_a_full_parcel_is_one(self):
        self.assertEqual((parcels("kustpost", 25), parcels("kustpost", 50)), (1, 2))

    def test_f_other_carriers_send_one(self):
        self.assertEqual((parcels("snelvoet", 100), parcels("bezorgbij", 30)), (1, 1))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
