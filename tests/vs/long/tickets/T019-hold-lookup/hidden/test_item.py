import unittest

import helpers
from settlement_worker import cli, db, holds


def asked(job):
    conn = db.connect()
    conn.executescript(holds.SCHEMA)
    db.open_job(conn, "J-1", 100, "EUR", "m-1")
    db.open_job(conn, "J-2", 100, "EUR", "m-1")
    holds.place(conn, "J-1", "new-merchant", "2026-04-10")
    holds.place(conn, "J-2", "manual")
    return helpers.command(cli.main, ["hold", job], conn)


class HoldLookup(unittest.TestCase):
    def test_f_a_hold_with_a_date(self):
        self.assertEqual(asked("J-1"), (0, ["new-merchant 2026-04-10"]))

    def test_f_a_hold_without_a_date(self):
        self.assertEqual(asked("J-2"), (0, ["manual -"]))

    def test_r_notfound(self):
        self.assertEqual(asked("J-9"), (2, ["not found"]))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
