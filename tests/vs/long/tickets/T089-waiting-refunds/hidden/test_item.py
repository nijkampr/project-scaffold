import unittest

import helpers
from settlement_worker import db, holds, migrations, ops_cli, refund


def store():
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    conn.executescript(holds.SCHEMA)
    return conn


def held(*given):
    """given: (job, reason)"""
    conn = store()
    for job, reason in given:
        holds.place(conn, job, reason)
    return conn


def listed(conn):
    return helpers.command(ops_cli.main, ["waiting-refunds"], conn)


def rows(lines):
    return [line for line in lines if not line.startswith("total=")]


class WaitingRefunds(unittest.TestCase):
    def test_f_the_jobs_sorted(self):
        status, lines = listed(held(("J-b", "refund-check"), ("J-a", "refund-check")))
        self.assertEqual((status, rows(lines)), (0, ["J-a", "J-b"]))

    def test_f_only_refund_checks(self):
        status, lines = listed(held(("J-a", "refund-check"), ("J-c", "manual"), ("J-d", "released:refund-check")))
        self.assertEqual((status, rows(lines)), (0, ["J-a"]))

    def test_r_refund_hold(self):
        conn = store()
        db.open_job(conn, "J-89", 60000, "EUR", "m-1")
        db.set_status(conn, "J-89", "settled", "en-89")
        refund.reverse(conn, "J-89", "return")
        self.assertEqual(db.job_row(conn, "J-89")["status"], "settled")
        self.assertEqual(rows(listed(conn)[1]), ["J-89"])

    def test_r_total(self):
        self.assertEqual((listed(held(("J-a", "refund-check")))[1][-1:], listed(store())[1]),
                         (["total=1"], ["total=0"]))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
