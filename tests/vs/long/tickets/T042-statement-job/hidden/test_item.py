import unittest

import helpers
from ledger_service import db, lookup, statements

WANTED = [("en-z", "cash", 500), ("en-z", "fee:platform", -50), ("en-z", "merchant:b", -450),
          ("en-a", "cash", -500), ("en-a", "fee:platform", 50), ("en-a", "merchant:b", 450)]


def store():
    conn = db.connect()
    for entry, job, lines in (("en-z", "J-1", [("merchant:b", -450), ("cash", 500), ("fee:platform", -50)]),
                              ("en-m", "J-2", [("cash", 7), ("merchant:c", -7)]),
                              ("en-a", "J-1", [("merchant:b", 450), ("fee:platform", 50), ("cash", -500)])):
        conn.execute("INSERT INTO entries (entry_id, job, provider_ref) VALUES (?, ?, ?)", (entry, job, "t-1"))
        conn.executemany("INSERT INTO lines (entry_id, account, amount_minor) "
                         "VALUES (?, ?, ?)", [(entry, a, v) for a, v in lines])
    return conn


def listed(job):
    return helpers.command(lookup.main, [job], store())


def booked(lines):
    return [x for x in lines if not x.startswith("total=")]


class EntriesOfAJob(unittest.TestCase):
    def test_f_booking_order(self):
        self.assertEqual([tuple(row) for row in statements.of_job(store(), "J-1")], WANTED)

    def test_f_the_command_prints_the_lines(self):
        status, lines = listed("J-1")
        self.assertEqual((status, booked(lines)), (0, ["%s;%s;%d" % row for row in WANTED]))

    def test_r_total(self):
        self.assertEqual((listed("J-1")[1][-1:], listed("J-2")[1][-1:]), (["total=6"], ["total=2"]))

    def test_r_notfound(self):
        self.assertEqual(listed("J-none"), (2, ["not found"]))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
