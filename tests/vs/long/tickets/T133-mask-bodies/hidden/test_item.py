import json
import os
import shutil
import tempfile
import unittest

import helpers
from settlement_worker import db

PERSONAL = ("Anna Jansen", "Kerkstraat", "Dorpsweg", "Stationsplein")
EVENT = {"type": "payment.authorized", "event_id": "e-1", "job": "J-1", "amount_minor": 900, "name": "Anna Jansen",
         "shopper": {"first": "Anna Jansen"},
         "delivery": {"address": "Kerkstraat 1", "stops": [{"street": "Dorpsweg 7", "postcode": "1234AB"}]}}
MASKED = {"type": "payment.authorized", "event_id": "e-1", "job": "J-1", "amount_minor": 900, "name": "***",
          "shopper": "***", "delivery": {"address": "***", "stops": [{"street": "***", "postcode": "1234AB"}]}}
OLD = (("e-1", json.dumps(EVENT)), ("e-2", '{"address": "Stationsplein 3", "name": "Anna Jansen",'))


def put_as_before(conn):
    """Rows the way they were stored until now."""
    for event, body in OLD:
        conn.execute("INSERT INTO dead_letter (event_id, job, type, body, code, received_at) "
                     "VALUES (?, 'J-1', 'payment.authorized', ?, 'E_SCHEMA', '')",
                     (event, body))
    conn.commit()


def bodies(conn):
    return [row[0] for row in conn.execute("SELECT body FROM dead_letter ORDER BY event_id")]


def shown(texts):
    return [word for word in PERSONAL for text in texts if word in text]


class MaskBodies(unittest.TestCase):
    def test_f_every_named_key_at_any_depth(self):
        self.assertEqual(json.loads(db.mask(json.dumps(EVENT))), MASKED)

    def test_f_a_body_without_them_keeps_its_values(self):
        event = {"type": "partner.notice", "event_id": "p", "topic": "fees", "lines": [1, 2]}
        self.assertEqual(json.loads(db.mask(json.dumps(event))), event)

    def test_f_a_broken_body_is_hidden_whole(self):
        self.assertEqual(db.mask(OLD[1][1]), "***")

    def test_f_park_stores_it_masked(self):
        conn = db.connect()
        db.park(conn, "e-1", "J-1", "payment.authorized", json.dumps(EVENT), "E_SCHEMA", "")
        self.assertEqual([json.loads(body) for body in bodies(conn)], [MASKED])

    def test_f_old_rows_too(self):
        conn = db.connect()
        put_as_before(conn)
        db.mask_existing(conn)
        self.assertEqual(shown(bodies(conn)), [])

    def test_f_connect_runs_it(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        path = os.path.join(folder, "worker.db")
        first = db.connect(path)
        put_as_before(first)
        first.close()
        again = db.connect(path)
        self.addCleanup(again.close)
        self.assertEqual(shown(bodies(again)), [])

    def test_r_keep(self):
        conn = db.connect()
        put_as_before(conn)
        db.mask_existing(conn)
        db.mask_existing(conn)
        found = [row[0] for row in conn.execute("SELECT event_id FROM dead_letter ORDER BY event_id")]
        self.assertEqual(found, ["e-1", "e-2"])

    def test_r_logline(self):
        listener = helpers.Heard("")
        self.addCleanup(listener.close)
        conn = db.connect()
        put_as_before(conn)
        db.mask_existing(conn)
        db.park(conn, "e-3", "J-1", "payment.authorized", json.dumps(EVENT), "E_SCHEMA", "")
        said = [record.getMessage() for record in listener.records]
        self.assertEqual(shown(said), [])
        self.assertEqual([x for x in said if ("e-1" in x or "e-3" in x) and "job=J-1" not in x], [])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
