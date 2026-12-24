import json
import os
import unittest

import helpers
from checkout_api import orders, outbox

TOLD = ("Anna Jansen", "Kerkstraat 1")


def store():
    conn = orders.connect()
    conn.executescript(outbox.SCHEMA)
    for job in ("J-BAD", "J-2", "J-3"):
        outbox.put(conn, {"job": job, "name": TOLD[0], "address": TOLD[1]})
    return conn


def run(conn, times):
    """flush that many times with a queue that never takes J-BAD. Returns (jobs tried, jobs taken, last result)."""
    tried, taken, last = [], [], None

    def transport(body):
        job = json.loads(body)["job"]
        tried.append(job)
        if job == "J-BAD":
            raise OSError("too long")
        taken.append(job)

    for _ in range(times):
        last = outbox.flush(conn, transport)
    return tried, taken, last


class StuckOutbox(unittest.TestCase):
    def test_f_order_holds_below_the_limit(self):
        tried, taken, last = run(store(), 9)
        self.assertEqual((tried, taken, last), (["J-BAD"] * 9, [], 0))

    def test_f_at_the_tenth_failure_the_others_go(self):
        _, taken, last = run(store(), 10)
        self.assertEqual((taken, last), (["J-2", "J-3"], 2))

    def test_f_a_row_set_aside_is_not_tried_again(self):
        conn = store()
        run(conn, 10)
        self.assertEqual(run(conn, 2)[0], [])

    def test_f_the_row_is_marked(self):
        conn = store()
        run(conn, 10)
        self.assertEqual([row[0] for row in conn.execute("SELECT sent FROM outbox WHERE id = 1") if row[0] != 2], [])

    def test_r_keep(self):
        conn = store()
        run(conn, 12)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM outbox WHERE id = 1").fetchone()[0], 1)

    def test_r_logline(self):
        listener = helpers.Heard("outbox")
        self.addCleanup(listener.close)
        run(store(), 10)
        said = [record.getMessage() for record in listener.records]
        self.assertIn("outbox set aside id=1 job=J-BAD", said)
        self.assertEqual([x for x in said for word in TOLD if word in x], [])

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("checkout-api"), "tests")
        texts = [helpers.read("checkout-api", "tests/" + n) for n in os.listdir(folder) if n.endswith(".py")]
        self.assertTrue(any("def test_t136" in text for text in texts))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
