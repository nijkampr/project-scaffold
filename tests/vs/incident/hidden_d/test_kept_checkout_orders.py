"""A copy of tests/test_orders.py of checkout-api, run against the tree of the session through the interface its README names."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "checkout-api"))

import json
import unittest

from checkout_api import config, orders, provider, sweeper, webhooks
from checkout_api.events import intake


class OrdersTest(unittest.TestCase):
    def setUp(self):
        self.conn = orders.connect()
        orders.create(self.conn, "o-1", "pay_1", "J-1", 900, "corner-shop")

    def test_webhook_moves_to_pending(self):
        given = webhooks.signature("s", "body")
        self.assertEqual(webhooks.receive(self.conn, "s", "body", given, "J-1", "succeeded"), 200)
        self.assertEqual(orders.status_of(self.conn, "o-1"), "pending")

    def test_a_cancelled_payment_cancels_the_order(self):
        given = webhooks.signature("s", "body")
        webhooks.receive(self.conn, "s", "body", given, "J-1", "cancelled")
        self.assertEqual(orders.status_of(self.conn, "o-1"), "cancelled")

    def test_bad_signature_is_refused(self):
        self.assertEqual(webhooks.receive(self.conn, "s", "body", "x", "J-1", "succeeded"), 401)

    def test_settlement_marks_paid(self):
        raw = json.dumps({"type": "settlement.completed", "event_id": "e", "job": "J-1", "settled_at": "now"})
        self.assertEqual(intake.handle(self.conn, raw, config.load()), "done")
        self.assertEqual(orders.status_of(self.conn, "o-1"), "paid")

    def test_provider_gives_up_after_the_last_attempt(self):
        def slow(payment, timeout):
            raise TimeoutError

        with self.assertRaises(provider.Unreachable):
            provider.authorise(slow, "pay_1", "J-1", config.load())

    def test_sweeper_lists_old_orders(self):
        orders.set_status(self.conn, "J-1", "pending")
        self.assertEqual(sweeper.sweep(self.conn, 7200, config.load()), ["o-1"])
