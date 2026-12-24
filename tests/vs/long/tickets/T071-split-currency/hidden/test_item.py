import json
import unittest

import helpers
from ledger_service import book, db, migrations
from ledger_service.events import builders

SPLIT = [("cash", 500), ("merchant:1", -450), ("fee:platform", -50)]
SINGLE = [("cash", 500), ("merchant:1", -500)]


def entry(lines, job="J-71"):
    return {"entry_id": "en-" + job, "job": job, "provider_ref": "t-71", "lines": lines}


def published(lines):
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    sent = []
    book.book_and_publish(conn, entry(lines), sent.append)
    return [json.loads(body) for body in sent]


class FeeCurrency(unittest.TestCase):
    def test_f_a_split_booking_names_the_fee_currency(self):
        self.assertEqual([event.get("fee_currency") for event in published(SPLIT)], ["EUR"])

    def test_f_single_bookings_as_before(self):
        events = published(SINGLE)
        self.assertEqual(len(events), 1)
        self.assertNotIn("fee_currency", events[0])

    def test_f_the_builder_takes_a_currency(self):
        self.assertEqual(builders.booked_split_v(entry(SPLIT), currency="SEK")["fee_currency"], "SEK")
        self.assertEqual(builders.booked_split_v(entry(SPLIT))["fee_currency"], "EUR")

    def test_r_wire(self):
        event = published(SPLIT)[0]
        self.assertEqual({key: event.get(key) for key in ("type", "event_id", "job", "entry_id", "amount_minor",
                                                          "txn_ref", "fee_minor")},
                         {"type": "entry.booked", "event_id": "ev-en-J-71", "job": "J-71", "entry_id": "en-J-71",
                          "amount_minor": 500, "txn_ref": "t-71", "fee_minor": -50})

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
