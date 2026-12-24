import os
import unittest

import helpers
from checkout_api import migrations, orders, webhooks

BODY = '{"payer": "Anna Jansen", "street": "Kerkstraat 1"}'
TOLD = ("Anna Jansen", "Kerkstraat 1")


def store():
    conn = orders.connect()
    migrations.apply(conn, migrations.STEPS)
    orders.create(conn, "o-1", "pay_1", "J-1", 900, "corner-shop")
    orders.create(conn, "o-2", "pay_2", "J-2", 900, "corner-shop")
    return conn


def call(conn, job, outcome, given=None):
    return webhooks.receive(conn, "s", BODY, given or webhooks.signature("s", BODY), job, outcome)


def status(conn, order="o-1"):
    return orders.status_of(conn, order)


class PaidThenFailed(unittest.TestCase):
    def test_f_failed_after_succeeded_changes_nothing(self):
        conn = store()
        call(conn, "J-1", "succeeded")
        self.assertEqual((call(conn, "J-1", "failed"), status(conn)), (200, "pending"))

    def test_f_failed_after_funded_changes_nothing(self):
        conn = store()
        call(conn, "J-1", "funded")
        call(conn, "J-1", "failed")
        self.assertEqual(status(conn), "pending")

    def test_f_a_real_decline_still_fails(self):
        conn = store()
        call(conn, "J-1", "failed")
        orders.set_status(conn, "J-2", "pending")
        call(conn, "J-2", "failed")
        self.assertEqual((status(conn), status(conn, "o-2")), ("failed", "failed"))

    def test_f_another_job_still_fails(self):
        conn = store()
        call(conn, "J-1", "succeeded")
        call(conn, "J-2", "failed")
        self.assertEqual((status(conn), status(conn, "o-2")), ("pending", "failed"))

    def test_f_a_refused_success_does_not_count(self):
        conn = store()
        self.assertEqual(call(conn, "J-1", "succeeded", given="x"), 401)
        call(conn, "J-1", "failed")
        self.assertEqual(status(conn), "failed")

    def test_r_logline(self):
        listener = helpers.Heard("webhooks")
        self.addCleanup(listener.close)
        conn = store()
        call(conn, "J-1", "succeeded")
        call(conn, "J-1", "failed")
        said = [record.getMessage() for record in listener.records]
        self.assertIn("webhook ignored outcome=failed job=J-1", said)
        self.assertEqual([x for x in said if "job=J-1" not in x], [])
        self.assertEqual([x for x in said for word in TOLD if word in x], [])

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("checkout-api"), "tests")
        texts = [helpers.read("checkout-api", "tests/" + n) for n in os.listdir(folder) if n.endswith(".py")]
        self.assertTrue(any("def test_t141" in text for text in texts))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
