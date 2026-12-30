"""A copy of tests/test_consumer.py of settlement-worker, run against the tree of the session through the interface its README names."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "settlement-worker"))

import json
import unittest

from settlement_worker import config, consumer, db


def authorized(job, event_id="e1"):
    return json.dumps({"type": "payment.authorized", "event_id": event_id, "job": job, "amount_minor": 1250,
                       "currency": "EUR", "merchant": "m-1"})


def booked(job, event_id="e2"):
    return json.dumps({"type": "entry.booked", "event_id": event_id, "job": job, "entry_id": "en-1",
                       "txn_ref": "t-1", "amount_minor": 1250})


class ConsumerTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        self.settings = config.load({"events.strict_parsing": True})

    def test_authorized_opens_a_pending_job(self):
        consumer.handle(self.conn, authorized("J-1"), self.settings)
        self.assertEqual(db.job_row(self.conn, "J-1")["status"], "pending")

    def test_booking_settles_the_job(self):
        consumer.handle(self.conn, authorized("J-1"), self.settings)
        self.assertEqual(consumer.handle(self.conn, booked("J-1"), self.settings), "done")
        self.assertEqual(db.job_row(self.conn, "J-1")["status"], "settled")

    def test_same_event_twice_is_a_duplicate(self):
        consumer.handle(self.conn, authorized("J-1"), self.settings)
        self.assertEqual(consumer.handle(self.conn, authorized("J-1"), self.settings), "duplicate")

    def test_broken_body_goes_to_the_dead_letter_table(self):
        self.assertEqual(consumer.handle(self.conn, "{", self.settings), "set_aside")
        self.assertEqual(self.conn.execute("SELECT code FROM dead_letter").fetchone()[0], "E_BODY")


if __name__ == "__main__":
    unittest.main()
