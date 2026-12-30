"""A copy of tests/test_shop.py of checkout-api, run against the tree of the session through the interface its README names."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "checkout-api"))

import unittest

from checkout_api import addresses, basket, carriers, coupons, idempotency, migrations, money, orders, outbox, pricing


class MoneyTest(unittest.TestCase):
    def test_amounts_are_read_with_a_comma_or_a_point(self):
        self.assertEqual((money.parse("12,5"), money.parse("12.50"), money.parse("12")), (1250, 1250, 1200))
        with self.assertRaises(ValueError):
            money.parse("12.505")

    def test_a_split_keeps_every_cent(self):
        self.assertEqual(sum(money.split(1000, (1, 1, 1))), 1000)


class BasketTest(unittest.TestCase):
    def test_the_same_article_is_one_line(self):
        lines = basket.checked([basket.line("a", 1, 100), basket.line("a", 2, 100)])
        self.assertEqual((len(lines), basket.total(lines)), (1, 300))

    def test_an_empty_basket_is_refused(self):
        with self.assertRaises(basket.BasketError):
            basket.checked([])

    def test_breakdown_gives_free_shipping_above_the_threshold(self):
        self.assertEqual(pricing.breakdown([basket.line("a", 1, 9000, 500)], "nl")["shipping"], 0)

    def test_carriers_depend_on_the_number_of_articles(self):
        self.assertIn("pakjesmaat", carriers.offered("nl", 500, 2))
        self.assertNotIn("pakjesmaat", carriers.offered("nl", 500, 40))

    def test_postcode_of_another_market_is_refused(self):
        with self.assertRaises(ValueError):
            addresses.postcode("de", "1234AB")


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.conn = orders.connect()
        migrations.apply(self.conn, migrations.STEPS)

    def test_a_migration_is_applied_once(self):
        self.assertEqual(migrations.apply(self.conn, migrations.STEPS), [])

    def test_a_code_is_used_once_per_order(self):
        coupons.add(self.conn, "spring", "fixed", 500, 1, expires=10)
        self.assertEqual(coupons.redeem(self.conn, "SPRING", "o-1", 900, now=1), 500)
        self.assertEqual(coupons.redeem(self.conn, "spring", "o-1", 900, now=1), 500)
        self.assertEqual(coupons.redeem(self.conn, "spring", "o-2", 900, now=1), 0)

    def test_a_key_reused_with_another_body_is_refused(self):
        idempotency.once(self.conn, "k", {"a": 1}, 0, lambda: {"ok": 1})
        with self.assertRaises(idempotency.Conflict):
            idempotency.once(self.conn, "k", {"a": 2}, 0, lambda: {})

    def test_the_outbox_stops_at_the_first_failure(self):
        outbox.put(self.conn, {"n": 1})
        outbox.put(self.conn, {"n": 2})

        def down(body):
            raise OSError("away")

        self.assertEqual(outbox.flush(self.conn, down), 0)
        self.assertEqual(len(outbox.waiting(self.conn)), 2)
