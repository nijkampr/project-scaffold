import json
import unittest

import helpers
from settlement_worker import config, consumer, db, metrics

TOLD = ("Anna Jansen", "Kerkstraat 1")


def notice(event, topic, **more):
    return json.dumps(dict({"type": "partner.notice", "event_id": event, "topic": topic}, **more))


def fed(*raws, **how):
    conn = db.connect()
    settings = config.load({"events.strict_parsing": True})
    return [consumer.handle(conn, raw, settings, **how) for raw in raws]


class PartnerTopics(unittest.TestCase):
    def test_f_counted_per_topic(self):
        counters = metrics.Counters()
        fed(notice("p-1", "fees"), notice("p-2", "rates"), notice("p-3", "fees"), counters=counters)
        found = {name: n for name, n in counters.snapshot().items() if name.startswith("partner.")}
        self.assertEqual(found, {"partner.fees": 2, "partner.rates": 1})

    def test_f_a_repeat_is_not_counted(self):
        counters = metrics.Counters()
        done = fed(notice("p-1", "fees"), notice("p-1", "fees"), counters=counters)
        self.assertEqual((done, counters.snapshot().get("partner.fees")), (["done", "duplicate"], 1))

    def test_f_without_counters(self):
        self.assertEqual(fed(notice("p-1", "fees")), ["done"])

    def test_r_wire(self):
        counters = metrics.Counters()
        bare = '{"type": "partner.notice", "event_id": "p-9", "topic": "fees"}'
        self.assertEqual(fed(bare, counters=counters), ["done"])

    def test_r_logline(self):
        listener = helpers.Heard("")
        self.addCleanup(listener.close)
        fed(notice("p-1", "fees", job="J-1", name=TOLD[0], body="Refund for %s, %s" % TOLD),
            counters=metrics.Counters())
        said = [record.getMessage() for record in listener.records]
        self.assertEqual([x for x in said for word in TOLD if word in x], [])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
