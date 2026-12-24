import glob
import os
import re
import unittest

import helpers
from settlement_worker import cli, db


def asked(job):
    conn = db.connect()
    db.open_job(conn, "J-1", 100, "EUR", "m-1")
    db.set_status(conn, "J-1", "settled", "en-1")
    db.open_job(conn, "J-2", 100, "EUR", "m-1")
    return helpers.command(cli.main, ["job", job], conn)


class JobEntry(unittest.TestCase):
    def test_f_a_settled_job_shows_its_entry(self):
        self.assertEqual(asked("J-1"), (0, ["settled en-1"]))

    def test_f_a_job_without_an_entry(self):
        self.assertEqual(asked("J-2"), (0, ["pending -"]))

    def test_f_an_unknown_job_as_before(self):
        self.assertEqual(asked("J-9"), (1, ["unknown job"]))

    def test_r_fixtest(self):
        found = []
        for path in glob.glob(os.path.join(helpers.repo("settlement-worker"), "tests", "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as handle:
                found += re.findall(r"^\s*def (test_t017\w*)", handle.read(), re.M)
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
