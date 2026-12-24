import os
import unittest

import helpers
from ledger_service import db, health, migrations, outbox


def store(waiting, sent=0):
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    for number in range(waiting + sent):
        outbox.put(conn, {"job": "J-%d" % number})
    conn.execute("UPDATE outbox SET sent = 1 WHERE id <= ?", (sent,))
    return conn


class LedgerStuck(unittest.TestCase):
    def test_f_at_the_number(self):
        self.assertEqual([outbox.stuck(store(n), after_rows=3) for n in (2, 3, 4)], [False, True, True])
        self.assertEqual([outbox.stuck(store(n)) for n in (99, 100)], [False, True])

    def test_f_sent_rows_do_not_count(self):
        self.assertFalse(outbox.stuck(store(2, sent=5), after_rows=3))

    def test_f_the_monitor_hears_it(self):
        self.assertEqual(helpers.command(health.main, ["outbox"], store(150))[1], ["outbox stuck"])
        self.assertEqual(helpers.command(health.main, ["outbox"], store(5, sent=200))[1], ["outbox ok"])

    def test_r_notfound(self):
        self.assertEqual(helpers.command(health.main, ["queue"], store(0)), (2, ["not found"]))

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("ledger-service"), "tests")
        texts = [helpers.read("ledger-service", "tests/" + n) for n in os.listdir(folder) if n.endswith(".py")]
        self.assertTrue(any("def test_t138" in text for text in texts))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
