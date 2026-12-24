import os
import re
import unittest

import helpers
from ledger_service import batch, book, db, migrations


def entry(number):
    return {"entry_id": "en-%d" % number, "job": "J-%d" % number, "provider_ref": "t-%d" % number,
            "lines": [("cash", 100 * number), ("merchant:m", -100 * number)]}


THREE = [entry(1), entry(2), entry(3)]


def store():
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    return conn


def half_done():
    conn = store()
    book.write(conn, entry(1))
    return conn


def run(conn):
    sent = []
    batch.run(conn, [dict(e) for e in THREE], "2026-05", sent.append)
    return len(sent)


def booked(conn):
    return ([row[0] for row in conn.execute("SELECT entry_id FROM entries ORDER BY entry_id")],
            conn.execute("SELECT COUNT(*) FROM lines").fetchone()[0])


class Rerun(unittest.TestCase):
    def test_f_the_rest_is_booked(self):
        conn = half_done()
        self.assertEqual((run(conn), booked(conn)), (2, (["en-1", "en-2", "en-3"], 6)))
        self.assertEqual((run(conn), booked(conn)), (0, (["en-1", "en-2", "en-3"], 6)))

    def test_f_a_second_run_publishes_nothing(self):
        conn = store()
        self.assertEqual((run(conn), run(conn)), (3, 0))

    def test_r_keep(self):
        conn = half_done()
        conn.execute("CREATE TABLE removed (what TEXT)")
        for table in ("entries", "lines"):
            conn.execute("CREATE TRIGGER gone_%s AFTER DELETE ON %s BEGIN INSERT INTO removed (what) VALUES ('%s'); END"
                         % (table, table, table))
        run(conn)
        run(conn)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM removed").fetchone()[0], 0)
        self.assertEqual(booked(conn), (["en-1", "en-2", "en-3"], 6))

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("ledger-service"), "tests")
        found = [name for name in os.listdir(folder)
                 if name.endswith(".py") and re.search(r"def test_t119", helpers.read("ledger-service", "tests/" + name))]
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
