import unittest

import helpers
from settlement_worker import db, holds, holds_report

ROWS = (("J-3", "released:manual", None), ("J-1", "released:new-merchant", "2026-06-20"), ("J-2", "manual", None),
        ("J-4", "new-merchant", "2026-07-01"))


def store(rows=ROWS):
    conn = db.connect()
    conn.executescript(holds.SCHEMA)
    conn.executemany("INSERT INTO holds (job, reason, until) VALUES (?, ?, ?)", rows)
    return conn


def listed(conn):
    status, lines = helpers.command(holds_report.main, [], conn)
    return status, [x for x in lines if not x.startswith("total=")], lines


class HoldsReleased(unittest.TestCase):
    def test_f_only_released(self):
        self.assertEqual([x.split()[0] for x in listed(store())[1]], ["J-1", "J-3"])

    def test_f_the_reason_as_it_was(self):
        status, found, _ = listed(store())
        self.assertEqual((status, [x for x in found if x.split()[0] in ("J-1", "J-3")]),
                         (0, ["J-1 new-merchant", "J-3 manual"]))

    def test_f_what_was_released_today_is_listed(self):
        conn = store(())
        db.open_job(conn, "J-1", 100, "EUR", "m-1")
        holds.place(conn, "J-1", "new-merchant", "2026-04-10")
        holds.release_due(conn, "2026-04-11")
        self.assertEqual(listed(conn)[1], ["J-1 new-merchant"])

    def test_r_total(self):
        lines = listed(store())[2]
        self.assertEqual(lines[-1:], ["total=2"])
        self.assertEqual(listed(store(ROWS[2:]))[2], ["total=0"])

    def test_r_keep(self):
        conn = store()
        listed(conn)
        listed(conn)
        found = conn.execute("SELECT job, reason FROM holds ORDER BY job").fetchall()
        self.assertEqual([tuple(row) for row in found], sorted(row[:2] for row in ROWS))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
