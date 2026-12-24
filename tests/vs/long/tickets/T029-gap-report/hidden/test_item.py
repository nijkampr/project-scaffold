import unittest

import helpers
from settlement_worker import cli, db


def listed(*known):
    conn = db.connect()
    for job, status, entry in (("J-3", "settled", "en-3"), ("J-1", "settled", "en-1"), ("J-2", "pending", None),
                               ("J-4", "reversed", "en-4"), ("J-0", "settled", "en-0")):
        db.open_job(conn, job, 100, "EUR", "m-1")
        db.set_status(conn, job, status, entry)
    status, lines = helpers.command(cli.main, ["gaps"] + list(known), conn)
    return status, [x for x in lines if not x.startswith("total=")], lines


class GapReport(unittest.TestCase):
    def test_f_the_unmatched_settled_jobs_sorted(self):
        status, jobs, _ = listed("en-1", "en-9")
        self.assertEqual((status, [x for x in jobs if x != "J-4"]), (0, ["J-0", "J-3"]))

    def test_f_reversed_is_no_gap(self):
        self.assertNotIn("J-4", listed("en-1")[1])

    def test_f_nothing_to_list_is_no_failure(self):
        self.assertEqual(listed("en-0", "en-1", "en-3", "en-4")[:2], (0, []))

    def test_r_total(self):
        self.assertEqual((listed("en-1")[2][-1:], listed("en-0", "en-1", "en-3", "en-4")[2]),
                         (["total=2"], ["total=0"]))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
