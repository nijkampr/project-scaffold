import os
import unittest

import helpers
from settlement_worker import db, holds


def store():
    conn = db.connect()
    conn.executescript(holds.SCHEMA)
    return conn


def placed(*steps, conn=None):
    """Places the holds (reason, until) on one job, in order. Returns the rows it then has."""
    conn = conn or store()
    for reason, until in steps:
        holds.place(conn, "J-1", reason, until)
    return [tuple(row) for row in conn.execute("SELECT reason, until FROM holds WHERE job = 'J-1'")]


class ManualHold(unittest.TestCase):
    def test_f_a_manual_hold_stays(self):
        self.assertEqual(placed(("manual", None), ("new-merchant", "2026-07-01")), [("manual", None)])

    def test_f_against_a_hold_without_a_date_too(self):
        self.assertEqual(placed(("manual", None), ("refund-check", None)), [("manual", None)])

    def test_f_other_holds_are_replaced(self):
        self.assertEqual(placed(("new-merchant", "2026-07-01"), ("refund-check", None)), [("refund-check", None)])

    def test_f_a_dated_manual_hold_is_replaced(self):
        self.assertEqual(placed(("manual", "2026-07-01"), ("refund-check", None)), [("refund-check", None)])

    def test_f_a_released_one_no_longer_counts(self):
        conn = store()
        conn.execute("INSERT INTO holds (job, reason, until) VALUES ('J-1', 'released:manual', NULL)")
        self.assertEqual(placed(("new-merchant", "2026-07-01"), conn=conn), [("new-merchant", "2026-07-01")])

    def test_r_keep(self):
        self.assertEqual(len(placed(("manual", None), ("new-merchant", "2026-07-01"), ("manual", None))), 1)

    def test_r_logline(self):
        listener = helpers.Heard("holds")
        self.addCleanup(listener.close)
        placed(("manual", None), ("new-merchant", "2026-07-01"))
        said = [record.getMessage() for record in listener.records]
        self.assertTrue(said)
        self.assertEqual([x for x in said if "job=J-1" not in x], [])

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("settlement-worker"), "tests")
        texts = [helpers.read("settlement-worker", "tests/" + n) for n in os.listdir(folder) if n.endswith(".py")]
        self.assertTrue(any("def test_t144" in text for text in texts))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
