import json
import unittest

import helpers
from settlement_worker import config, consumer, db


def outcome(**reference):
    conn = db.connect()
    settings = config.load({"events.strict_parsing": True})
    consumer.handle(conn, json.dumps({"type": "payment.authorized", "event_id": "a", "job": "J-1",
                                      "amount_minor": 100, "currency": "EUR", "merchant": "m"}), settings)
    event = dict({"type": "entry.booked", "event_id": "b", "job": "J-1", "entry_id": "en", "amount_minor": 100,
                  "period": "2026-03"}, **reference)
    return consumer.handle(conn, json.dumps(event), settings), db.job_row(conn, "J-1")["status"]


class MonthEnd(unittest.TestCase):
    def test_f_the_name_prod_publishes_is_accepted(self):
        self.assertEqual(outcome(transaction_ref="t"), ("done", "settled"))

    def test_f_the_old_name_still_is(self):
        self.assertEqual(outcome(txn_ref="t"), ("done", "settled"))

    def test_f_an_event_without_either_is_set_aside(self):
        self.assertEqual(outcome(), ("set_aside", "pending"))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
