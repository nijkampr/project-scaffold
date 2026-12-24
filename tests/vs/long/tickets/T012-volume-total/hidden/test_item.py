import unittest

import helpers
from settlement_worker import cli, db


def listed(amounts, merchant="m-1"):
    conn = db.connect()
    for n, (status, amount) in enumerate(amounts):
        job = "J-%d" % n
        db.open_job(conn, job, amount, "EUR", "m-1")
        db.set_status(conn, job, status)
    db.open_job(conn, "J-other", 999, "EUR", "m-2")
    status, lines = helpers.command(cli.main, ["totals", merchant], conn)
    return status, [x for x in lines if not x.startswith("total=")], lines


THIRDS = (("settled", 1), ("pending", 1), ("reversed", 1))


class VolumeTotal(unittest.TestCase):
    def test_f_amounts_per_status_in_alphabetical_order(self):
        status, rows, _ = listed((("settled", 500), ("pending", 250), ("settled", 1000), ("pending", 250)))
        self.assertEqual((status, rows), (0, ["pending 500 2500", "settled 1500 7500"]))

    def test_f_every_status_has_its_line(self):
        self.assertEqual([x.split()[:2] for x in listed(THIRDS)[1]],
                         [["pending", "1"], ["reversed", "1"], ["settled", "1"]])

    def test_f_a_merchant_without_jobs_has_no_status_line(self):
        self.assertEqual(listed(THIRDS, "m-none")[:2], (0, []))

    def test_r_money(self):
        self.assertEqual(listed(THIRDS)[1], ["pending 1 3334", "reversed 1 3333", "settled 1 3333"])
        rows = listed((("pending", 1), ("reversed", 2), ("settled", 4)))[1]
        self.assertEqual(rows, ["pending 1 1429", "reversed 2 2857", "settled 4 5714"])

    def test_r_total(self):
        self.assertEqual((listed(THIRDS)[2][-1:], listed(THIRDS, "m-none")[2]), (["total=3"], ["total=0"]))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
