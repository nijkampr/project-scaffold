import json
import unittest

import helpers
from settlement_worker import db, ops_cli
try:
    from settlement_worker import migrations
except ImportError:  # the worker has no steps yet
    migrations = None

NAME, ADDRESS = "Wilma Testgebruiker", "Proefstraat 85"


def store(*events):
    """events: (event id, code, received)"""
    conn = db.connect()
    if migrations:
        migrations.apply(conn, migrations.STEPS)
    for event_id, code, at in events:
        body = json.dumps({"event_id": event_id, "name": NAME, "address": ADDRESS})
        db.park(conn, event_id, "J-" + event_id, "entry.booked", body, code, at)
    return conn


def three():
    return store(("late", "E_TYPE", "2026-05-09T10:00:00Z"), ("new", "E_SCHEMA", "2026-05-12T08:00:00Z"),
                 ("old", "E_SCHEMA", "2026-05-02T23:00:00Z"))


def listed(conn):
    return helpers.command(ops_cli.main, ["dead-letters"], conn)


def rows(lines):
    return [line for line in lines if not line.startswith("total=")]


class DeadLetterAge(unittest.TestCase):
    def test_f_code_count_oldest(self):
        status, lines = listed(three())
        self.assertEqual((status, rows(lines)), (0, ["E_SCHEMA 2 2026-05-02", "E_TYPE 1 2026-05-09"]))

    def test_f_nothing_set_aside(self):
        status, lines = listed(store())
        self.assertEqual((status, rows(lines)), (0, []))

    def test_r_total(self):
        self.assertEqual((listed(three())[1][-1:], listed(store())[1]), (["total=2"], ["total=0"]))

    def test_r_logline(self):
        heard = helpers.Heard("")
        try:
            listed(three())
        finally:
            heard.close()
        lines = [r.getMessage() for r in heard.records]
        oldest = sorted(line for line in lines if line.startswith("oldest dead letter code="))
        self.assertEqual(len(oldest), 2)
        self.assertIn("job=J-old", oldest[0])
        self.assertIn("job=J-late", oldest[1])
        self.assertEqual([line for line in lines if NAME in line or ADDRESS in line], [])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
