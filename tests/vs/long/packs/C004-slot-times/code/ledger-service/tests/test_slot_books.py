import unittest

from ledger_service.slot_books import book, statement, store


class Books(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.seq = 0

    def send(self, kind, ref, booking="SL-1", cents=395):
        self.seq += 1
        self.conn.execute("INSERT INTO feed VALUES (?, ?, ?, ?, 'delft', ?, '2026-02-10T02:30:00Z')",
                          (self.seq, kind, ref, booking, cents))

    def booked(self):
        book.run(self.conn, "2026-02-10")
        return [(r["kind"], r["ref"], r["cents"]) for r in self.conn.execute("SELECT * FROM entries ORDER BY id")]

    def test_a_fee_and_what_goes_back(self):
        self.send("fee", "SF-1")
        self.send("back", "SC-1")
        self.assertEqual(self.booked(), [("fee", "SF-1", 395), ("back", "SC-1", -395)])

    def test_a_statement_per_shop(self):
        self.send("fee", "SF-1")
        self.booked()
        self.assertEqual(statement.close(self.conn, "2026-02-16"), 1)


class Statement(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.number = 0

    def entry(self, shop, cents, day):
        self.number += 1
        self.conn.execute("INSERT INTO entries VALUES (?, ?, 'fee', ?, ?, ?, ?, NULL)",
                          ("SE-%d" % self.number, shop, "SF-%d" % self.number, "SL-%d" % self.number, cents, day))

    def close(self):
        statement.close(self.conn, "2026-02-16")
        return [(r["shop"], r["cents"]) for r in self.conn.execute("SELECT * FROM statements ORDER BY shop")]

    def test_the_week_before_the_monday(self):
        self.entry("delft", 295, "2026-02-09")
        self.entry("delft", 395, "2026-02-15")
        self.entry("delft", 100, "2026-02-08")
        self.entry("delft", 100, "2026-02-16")
        self.assertEqual(self.close(), [("delft", 690)])

    def test_each_shop_has_its_own(self):
        self.entry("gouda", -295, "2026-02-11")
        self.entry("assen", 295, "2026-02-12")
        self.assertEqual(self.close(), [("assen", 295), ("gouda", -295)])
