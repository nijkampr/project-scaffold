import os
import re
import unittest

import helpers
from settlement_worker import db, reconcile
try:
    from settlement_worker import migrations
except ImportError:  # the worker has no steps yet
    migrations = None


def store(*jobs):
    """jobs: (job, statuses in the order the job went through them, entry id)"""
    conn = db.connect()
    if migrations:
        migrations.apply(conn, migrations.STEPS)
    for job, statuses, entry in jobs:
        db.open_job(conn, job, 500, "EUR", "m-1")
        for status in statuses:
            db.set_status(conn, job, status, entry)
    return conn


def one_each_way():
    return store(("J-5", ("settled",), "en-5"), ("J-1", ("settled",), "en-1"), ("J-2", ("settled",), "en-2"),
                 ("J-4", (), None))


class Reconcile(unittest.TestCase):
    def test_f_an_entry_without_a_job(self):
        self.assertEqual(list(reconcile.run(one_each_way(), {"en-1", "en-9", "en-8"})),
                         ["J-2", "J-5", "en-8", "en-9"])

    def test_f_what_matches_is_no_gap(self):
        self.assertEqual(list(reconcile.run(one_each_way(), {"en-1", "en-2", "en-5"})), [])

    def test_f_the_finish_line(self):
        heard = helpers.Heard("reconcile")
        try:
            reconcile.run(one_each_way(), {"en-1", "en-9"})
        finally:
            heard.close()
        self.assertEqual([r.getMessage() for r in heard.records if "finished" in r.getMessage()],
                         ["reconcile finished checked=3 gaps=3"])

    def test_f_reversed_jobs_are_no_gap(self):
        conn = store(("J-1", ("settled",), "en-1"), ("J-3", ("settled", "reversed"), "en-3"))
        self.assertEqual(list(reconcile.run(conn, {"en-1", "en-3", "en-3-r"})), [])

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("settlement-worker"), "tests")
        found = [name for name in os.listdir(folder) if name.endswith(".py")
                 and re.search(r"^\s*def test_t082", helpers.read("settlement-worker", "tests/" + name), re.M)]
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
