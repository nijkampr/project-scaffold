"""A copy of tests/test_gateway.py of checkout-api, run against the tree of the session through the interface its README names."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "checkout-api"))

import unittest

from checkout_api import providers, config
from checkout_api.gateway import limits, ratelimit, router


class GatewayTest(unittest.TestCase):
    def route(self, body, limit=100):
        return router.handle("POST", "/v1/webhooks/provider", body, {"gateway.max_body_bytes": limit}, "r1",
                             lambda *a: 200)

    def test_a_body_at_the_limit_passes_and_one_above_is_refused(self):
        self.assertEqual((self.route("x" * 100), self.route("x" * 101)), (200, 413))

    def test_an_unknown_path_is_not_forwarded(self):
        self.assertFalse(limits.known("/admin"))

    def test_the_bucket_refills(self):
        bucket = ratelimit.Bucket(1, 1)
        self.assertEqual((bucket.take(0), bucket.take(0), bucket.take(2)), (True, False, True))

    def test_environments_can_override_the_defaults(self):
        self.assertIn("gateway.max_body_bytes", config.load(environment="dev"))

    def test_an_unknown_method_is_refused(self):
        with self.assertRaises(ValueError):
            providers.for_method("barter")
