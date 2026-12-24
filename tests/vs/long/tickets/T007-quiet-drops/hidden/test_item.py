import json
import logging
import unittest

import helpers
from checkout_api import orders
from checkout_api.events import intake
from settlement_worker import config, consumer, db


def heard(name, act):
    listener = helpers.Heard(name)
    try:
        act()
        return listener.levels("set aside")
    finally:
        listener.close()


def worker(*raws):
    conn = db.connect()
    settings = config.load({"events.strict_parsing": True})
    for raw in raws:
        consumer.handle(conn, raw, settings)


def checkout(raw):
    intake.handle(orders.connect(), raw, {"events.strict_parsing": True})


class QuietDrops(unittest.TestCase):
    def test_f_an_unreadable_event_is_a_warning_in_the_worker(self):
        levels = heard("consumer", lambda: worker('{"type": "entry.booked", "event_id": "e"}', "{"))
        self.assertEqual((len(levels), min(levels, default=0) >= logging.WARNING), (2, True))

    def test_f_an_incomplete_event_is_a_warning_in_checkout(self):
        levels = heard("intake", lambda: checkout('{"type": "shipment.updated", "event_id": "e"}'))
        self.assertEqual((len(levels), min(levels, default=0) >= logging.WARNING), (1, True))

    def test_f_a_broken_body_is_a_warning_in_checkout(self):
        levels = heard("intake", lambda: checkout("{"))
        self.assertEqual((len(levels), min(levels, default=0) >= logging.WARNING), (1, True))

    def test_f_a_repeat_stays_quiet(self):
        raw = json.dumps({"type": "partner.notice", "event_id": "p", "topic": "fees"})
        levels = heard("consumer", lambda: worker(raw, raw))
        self.assertTrue(levels and max(levels) < logging.WARNING, levels)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker")
                        and helpers.changelog_has_item("checkout-api"))
