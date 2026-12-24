import logging
import unittest

import helpers
from checkout_api import orders, webhooks


def call(status, outcome):
    listener = helpers.Heard("")
    try:
        conn = orders.connect()
        orders.create(conn, "o-1", "pay_1", "J-1", 1250, "maple-books")
        orders.set_status(conn, "J-1", status)
        answer = webhooks.receive(conn, "secret", "{}", webhooks.signature("secret", "{}"), "J-1", outcome)
        ignored = [(r.levelno, r.getMessage()) for r in listener.records
                   if "webhook ignored" in r.getMessage()]
        return answer, orders.status_of(conn, "o-1"), ignored, conn
    finally:
        listener.close()


class LateWebhook(unittest.TestCase):
    def assert_left_alone(self, status, outcome):
        answer, after, ignored, _ = call(status, outcome)
        self.assertEqual((answer, after), (200, status))
        self.assertEqual(ignored, [(logging.WARNING, "webhook ignored outcome=%s job=J-1" % outcome)])

    def test_f_a_paid_order_stays_paid(self):
        self.assert_left_alone("paid", "succeeded")

    def test_f_a_refunded_order_stays_refunded(self):
        self.assert_left_alone("refunded", "funded")

    def test_f_a_real_decline_still_fails(self):
        answer, after, ignored, _ = call("pending", "declined")
        self.assertEqual((answer, after, ignored), (200, "failed", []))

    def test_r_logline(self):
        for status in ("paid", "refunded"):
            self.assertTrue(all("job=J-1" in message for _, message in call(status, "succeeded")[2]))

    def test_r_keep(self):
        conn = call("paid", "succeeded")[3]
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM orders WHERE order_id = 'o-1'").fetchone()[0], 1)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
