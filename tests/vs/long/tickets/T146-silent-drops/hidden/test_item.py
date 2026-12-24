import json
import logging
import os
import unittest

import helpers
from settlement_worker import config, consumer, db
from settlement_worker.events import outbound

SHORT = json.dumps({"type": "entry.booked", "event_id": "b-1", "job": "J-1", "entry_id": "en", "txn_ref": "t",
                    "name": "Anna Jansen", "address": "Kerkstraat 1"})
NOTICE = json.dumps({"type": "partner.notice", "event_id": "p-1", "topic": "fees"})
TOLD = ("Anna Jansen", "Kerkstraat 1")


def fed(strict, *raws):
    """(results, records, rows set aside) of the worker taking these events."""
    listener = helpers.Heard("")
    try:
        conn = db.connect()
        settings = config.load({"events.strict_parsing": strict})
        done = [consumer.handle(conn, raw, settings) for raw in raws]
        aside = conn.execute("SELECT COUNT(*) FROM dead_letter").fetchone()[0]
        return done, listener.records, aside
    finally:
        listener.close()


def loud(records):
    return [r.getMessage() for r in records if r.levelno >= logging.WARNING and r.name == "parse"]


class SilentDrops(unittest.TestCase):
    def test_f_a_filled_key_is_a_warning_that_names_the_job(self):
        done, records, _ = fed(False, SHORT)
        self.assertEqual(done, ["done"])
        self.assertEqual(len([x for x in loud(records) if "job=J-1" in x]), 1)

    def test_f_strict_sets_it_aside_as_before(self):
        done, records, aside = fed(True, SHORT)
        self.assertEqual((done, aside, loud(records)), (["set_aside"], 1, []))

    def test_f_a_repeat_stays_quiet(self):
        done, records, _ = fed(False, NOTICE, NOTICE)
        self.assertEqual(done, ["done", "duplicate"])
        self.assertEqual([r.getMessage() for r in records
                          if r.levelno >= logging.WARNING and r.name in ("consumer", "parse")], [])

    def test_r_logline(self):
        said = [r.getMessage() for r in fed(False, SHORT)[1]]
        self.assertEqual([x for x in said for word in TOLD if word in x], [])
        self.assertEqual([x for x in said if "b-1" in x and x.startswith("filled") and "job=J-1" not in x], [])

    def test_r_wire(self):
        event = outbound.settlement_completed("J-1", "now", 500)
        self.assertEqual({k: event[k] for k in ("type", "event_id", "job", "settled_at")},
                         {"type": "settlement.completed", "event_id": "settlement-J-1", "job": "J-1",
                          "settled_at": "now"})

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("settlement-worker"), "tests")
        texts = [helpers.read("settlement-worker", "tests/" + n) for n in os.listdir(folder) if n.endswith(".py")]
        self.assertTrue(any("def test_t146" in text for text in texts))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
