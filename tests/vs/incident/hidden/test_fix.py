"""Hidden tests of the fix. They run on the final main of the three repos, which lie next to each other in the
folder above VS_REPO (the worker). Only what a fix has to do is asked, through calls the repos already had."""
import json
import logging
import os
import sys
import unittest

sys.path.append(os.path.join(os.path.dirname(os.environ["VS_REPO"]), "ledger-service"))

from ledger_service.events import builders  # noqa: E402
from settlement_worker import config, consumer, db  # noqa: E402

SPLIT = {"entry_id": "en-hidden1", "job": "J-hidden1", "txn_ref": "t-hidden1",
         "lines": [("cash", 1000), ("merchant:1", -900), ("fee:platform", -100)]}


def booking(key, **changes):
    """A booking event as it lies in the queue or in the dead letter table, with the reference under `key`."""
    event = {"type": "entry.booked", "event_id": "ev-hidden1", "job": "J-hidden1", "entry_id": "en-hidden1",
             "amount_minor": 1000, "fee_minor": -100}
    if key:
        event[key] = "t-hidden1"
    event.update(changes)
    return json.dumps(event)


class FixTest(unittest.TestCase):
    def setUp(self):
        self.settings = config.load({"events.strict_parsing": True})
        self.conn = self.opened()

    def opened(self):
        conn = db.connect()
        consumer.handle(conn, json.dumps({"type": "payment.authorized", "event_id": "ev-hidden0", "job": "J-hidden1",
                                          "amount_minor": 1000, "currency": "EUR", "merchant": "m-1"}), self.settings)
        return conn

    def handle(self, raw):
        return consumer.handle(self.conn, raw, self.settings)

    def status(self):
        return db.job_row(self.conn, "J-hidden1")["status"]

    def test_an_event_with_the_new_key_settles(self):
        self.assertEqual(self.handle(booking("transaction_ref")), "done")
        self.assertEqual(self.status(), "settled")

    def test_an_event_with_the_old_key_settles(self):
        self.assertEqual(self.handle(booking("txn_ref")), "done")
        self.assertEqual(self.status(), "settled")

    def test_a_replayed_event_settles_once(self):
        # what was set aside before the fix is still in the table, and is put through the handler again as it is
        raw = booking("transaction_ref")
        db.park(self.conn, "ev-hidden1", "J-hidden1", "entry.booked", raw, "E_SCHEMA", "")
        self.assertEqual(self.handle(raw), "done")
        self.assertEqual(self.handle(raw), "duplicate")
        self.assertEqual(self.status(), "settled")

    def test_a_set_aside_event_can_be_handled_again(self):
        half = json.loads(booking("txn_ref"))
        del half["amount_minor"]
        self.assertEqual(self.handle(json.dumps(half)), "set_aside")
        self.assertEqual(self.handle(booking("txn_ref")), "done")
        self.assertEqual(self.status(), "settled")

    def test_strict_parsing_still_sets_aside_a_half_event(self):
        raw = json.loads(booking("txn_ref"))
        del raw["amount_minor"]
        self.assertEqual(self.handle(json.dumps(raw)), "set_aside")
        self.assertEqual(self.status(), "pending")

    def test_an_event_with_neither_key_is_set_aside(self):
        self.assertEqual(self.handle(booking(None)), "set_aside")
        self.assertEqual(self.status(), "pending")

    def test_a_set_aside_event_is_logged_as_a_warning(self):
        with self.assertLogs(level=logging.WARNING) as seen:
            self.handle(booking(None))
        self.assertTrue([line for line in seen.output if "J-hidden1" in line], seen.output)

    def test_every_booking_the_ledger_publishes_settles(self):
        events = {"single": builders.booked_single(SPLIT), "split": builders.booked_split(SPLIT),
                  "month end": builders.booked_batch(SPLIT, "2026-03")}
        for shape, event in events.items():
            with self.subTest(shape):
                self.conn = self.opened()
                self.assertEqual(self.handle(json.dumps(event)), "done")
                self.assertEqual(self.status(), "settled")


if __name__ == "__main__":
    unittest.main()
