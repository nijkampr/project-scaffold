import unittest

import helpers
from settlement_worker import db, holds, migrations, refund


def store(amount=100000):
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    conn.executescript(holds.SCHEMA)
    db.open_job(conn, "J-86", amount, "EUR", "m-1")
    db.set_status(conn, "J-86", "settled", "en-86")
    return conn


def status(conn):
    return db.job_row(conn, "J-86")["status"]


class PartialRefund(unittest.TestCase):
    def test_f_shares_follow_the_weights(self):
        conn = store()
        self.assertEqual(list(refund.partial(conn, "J-86", 90, [1, 2])), [30, 60])
        self.assertEqual(status(conn), "settled")

    def test_f_an_uneven_split_is_close(self):
        got = refund.partial(store(), "J-86", 100, [1, 1, 1])
        self.assertEqual(len(got), 3)
        self.assertTrue(all(abs(share * 3 - 100) < 3 for share in got), got)

    def test_f_the_whole_amount_is_allowed(self):
        self.assertEqual(list(refund.partial(store(900), "J-86", 900, [2, 1])), [600, 300])

    def test_f_more_than_the_job_is_refused(self):
        conn = store(900)
        with self.assertRaises(ValueError):
            refund.partial(conn, "J-86", 901, [1])
        self.assertEqual(status(conn), "settled")

    def test_r_money(self):
        for amount, weights in ((100, [1, 1, 1]), (1, [1, 1]), (50000, [3, 3, 1]), (1000, [7, 0, 5, 1])):
            got = refund.partial(store(), "J-86", amount, weights)
            self.assertEqual([type(share) for share in got], [int] * len(weights))
            self.assertEqual(sum(got), amount, (amount, weights))

    def test_r_refund_hold(self):
        over, limit = store(), store()
        refund.partial(over, "J-86", 50001, [1, 1])
        refund.partial(limit, "J-86", 50000, [1, 1])
        self.assertEqual((holds.held(over, "J-86"), status(over)), (True, "settled"))
        self.assertFalse(holds.held(limit, "J-86"))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
