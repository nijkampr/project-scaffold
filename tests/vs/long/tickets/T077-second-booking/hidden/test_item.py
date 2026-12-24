import os
import re
import unittest

import helpers
from ledger_service import book, db, integrity, migrations


def store():
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    return conn


def entry(ident):
    return {"entry_id": ident, "job": "J-77", "provider_ref": "t-77", "lines": [("cash", 500), ("merchant:1", -500)]}


def booked(*idents):
    conn = store()
    for ident in idents:
        book.write(conn, entry(ident))
    return conn


def count(conn):
    return tuple(conn.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0] for table in ("entries", "lines"))


def found_twice(*idents):
    conn = store()
    for ident in idents:  # written past the books: what an earlier release may have stored
        conn.execute("INSERT INTO entries (entry_id, job, provider_ref) VALUES (?, 'J-77', 't-77')", (ident,))
    return integrity.booked_twice(conn)


class SecondBooking(unittest.TestCase):
    def test_f_a_second_booking_is_refused(self):
        for other in ("en-other", "en-J-77-paid"):
            conn = booked("en-J-77")
            with self.assertRaises(book.Duplicate) as caught:
                book.write(conn, entry(other))
            self.assertEqual(caught.exception.args, ("J-77",))
            self.assertEqual(count(conn), (1, 2), other)

    def test_f_a_reversal_still_books(self):
        self.assertEqual(count(booked("en-J-77", "en-J-77-r")), (2, 4))

    def test_f_a_part_refund_still_books(self):
        self.assertEqual(count(booked("en-J-77", "en-J-77-p1", "en-J-77-p12")), (3, 6))

    def test_f_the_check_goes_by_the_same_ids(self):
        self.assertEqual(found_twice("en-J-77", "en-J-77-r", "en-J-77-p1", "en-J-77-p2"), [])
        self.assertEqual(found_twice("en-J-77", "en-other"), ["J-77"])

    def test_r_keeptests(self):
        source = helpers.read("ledger-service", "tests/test_books.py").split("\n")
        at = [n for n, line in enumerate(source) if line.strip().startswith("def test_a_job_booked_twice_is_found(")]
        self.assertEqual(len(at), 1)
        above = []
        for line in reversed(source[:at[0]]):
            if not line.strip().startswith(("#", "@")):
                break
            above.append(line.strip())
        self.assertFalse([line for line in above if "skip" in line and line.startswith("@")])
        body = []
        for line in source[at[0] + 1:]:
            if line.strip() and not line.startswith(" " * 8):
                break
            body.append(line)
        self.assertNotIn("skipTest", "\n".join(body))
        self.assertTrue([line for line in above if line.startswith("#") and "T077" in line])

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("ledger-service"), "tests")
        found = [name for name in os.listdir(folder) if name.endswith(".py")
                 and re.search(r"^\s*def test_t077", helpers.read("ledger-service", "tests/" + name), re.M)]
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
