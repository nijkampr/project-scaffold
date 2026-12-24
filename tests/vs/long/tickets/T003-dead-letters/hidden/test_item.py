import unittest

import helpers
from settlement_worker import cli, db


def store():
    conn = db.connect()
    for event, code, at in (("e-b", "E_SCHEMA", "2026-03-02T10:00:00Z"), ("e-a", "E_SCHEMA", "2026-03-03T10:00:00Z"),
                            ("e-c", "E_TYPE", "2026-03-01T10:00:00Z"), ("e-z", "E_SCHEMA", "2026-03-01T09:00:00Z")):
        db.park(conn, event, "J-1", "entry.booked", "{}", code, at)
    return conn


def listed(code):
    return helpers.command(cli.main, ["dead-letters", "--code", code], store())


class DeadLetters(unittest.TestCase):
    def test_f_the_events_of_a_code_oldest_first(self):
        status, lines = listed("E_SCHEMA")
        self.assertEqual((status, [x for x in lines if not x.startswith("total=")]), (0, ["e-z", "e-b", "e-a"]))

    def test_f_a_code_without_events_is_no_failure(self):
        status, lines = listed("E_NONE")
        self.assertEqual((status, [x for x in lines if not x.startswith("total=")]), (0, []))

    def test_f_without_a_code_the_counts_stay(self):
        self.assertEqual(helpers.command(cli.main, ["dead-letters"], store()),
                         (0, ["E_SCHEMA 3", "E_TYPE 1"]))

    def test_r_total(self):
        self.assertEqual((listed("E_SCHEMA")[1][-1:], listed("E_NONE")[1]), (["total=3"], ["total=0"]))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
