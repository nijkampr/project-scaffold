import unittest

import helpers
from ledger_service import db
from ledger_service.exports import owed

OURS = ("maple-lab", "cedar-sandbox", "copper-demo")
BOOKS = {"willow-books": 5000, "amber-studio": 1000, "linden-pantry": 7000, "harbor-cycles": 1001, "maple-lab": 9000,
         "cedar-sandbox": 8000, "copper-demo": 6000}


def store(books=BOOKS):
    conn = db.connect()
    for number, (merchant, amount) in enumerate(books.items()):
        conn.execute("INSERT INTO entries (entry_id, job, provider_ref) "
                     "VALUES (?, ?, 't')", ("en-%d" % number, "J-%d" % number))
        conn.executemany("INSERT INTO lines (entry_id, account, amount_minor) VALUES (?, ?, ?)",
                         [("en-%d" % number, "cash", amount), ("en-%d" % number, "merchant:" + merchant, -amount)])
    return conn


def theirs(pairs):
    return [tuple(pair) for pair in pairs if pair[0] not in OURS]


def printed(limit, conn):
    return helpers.command(owed.main, [str(limit)], conn)


def listing(lines):
    return [x for x in lines if not x.startswith("total=") and x.split(";")[0] not in OURS]


class OwedList(unittest.TestCase):
    def test_f_biggest_first(self):
        self.assertEqual(theirs(owed.rows(store(), 1500)), [("linden-pantry", 7000), ("willow-books", 5000)])

    def test_f_the_limit_itself(self):
        self.assertEqual(theirs(owed.rows(store(), 1000))[-1], ("harbor-cycles", 1001))

    def test_f_the_command(self):
        status, lines = printed(1500, store())
        self.assertEqual((status, listing(lines)), (0, ["linden-pantry;7000", "willow-books;5000"]))

    def test_d_our_test_shops_are_left_out(self):
        self.assertEqual([m for m, _ in owed.rows(store(), 0) if m in OURS], [])
        self.assertEqual([x for x in printed(0, store())[1] if x.split(";")[0] in OURS], [])

    def test_r_total(self):
        lines = printed(1500, store())[1]
        self.assertEqual(lines[-1:], ["total=%d" % (len(lines) - 1)])
        self.assertEqual(printed(10 ** 9, store())[1], ["total=0"])

    def test_r_money(self):
        big = 2 ** 53 + 1
        conn = store({"willow-books": big})
        amount = owed.rows(conn, 0)[0][1]
        self.assertEqual((type(amount), amount), (int, big))
        self.assertEqual(printed(0, conn)[1][0], "willow-books;%d" % big)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
