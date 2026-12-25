import unittest

from ledger_service.tip_statements import book, close, store


class Books(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def come_in(self, ref, driver="a", cents=200, day="2026-01-27"):
        with self.conn:
            self.conn.execute("INSERT INTO incoming VALUES (?, ?, 'TG1', ?, ?)", (ref, driver, cents, day))

    def statements(self):
        return [tuple(row) for row in self.conn.execute("SELECT driver, week, cents FROM statements ORDER BY id")]

    def test_an_entry_once(self):
        self.come_in("TL-1")
        self.assertEqual(len(book.run(self.conn)), 1)
        self.assertEqual(book.run(self.conn), [])

    def test_a_statement_per_driver(self):
        self.come_in("TL-1")
        self.come_in("TL-2", driver="b", cents=500)
        self.come_in("TL-3", cents=-50)
        book.run(self.conn)
        close.run(self.conn, "2026-02-02")
        self.assertEqual(self.statements(), [("a", "2026-01-26", 150), ("b", "2026-01-26", 500)])

    def test_an_entry_is_on_one_statement(self):
        self.come_in("TL-1")
        book.run(self.conn)
        close.run(self.conn, "2026-02-02")
        self.assertEqual(close.run(self.conn, "2026-02-09"), [])

    def test_the_statement_adds_up(self):
        for number, cents in enumerate((200, 300, 150), 1):
            self.come_in("TL-%d" % number, cents=cents)
        book.run(self.conn)
        self.assertEqual(len(close.run(self.conn, "2026-02-02")), 1)
        self.assertEqual(self.statements(), [("a", "2026-01-26", 650)])

    def test_nothing_to_tell_no_statement(self):
        self.assertEqual(close.run(self.conn, "2026-02-02"), [])

    def test_what_takes_back_is_booked_like_the_rest(self):
        self.come_in("TL-1", cents=-200)
        self.assertEqual(len(book.run(self.conn)), 1)
        self.assertEqual(self.conn.execute("SELECT driver, cents FROM entries").fetchone()[:2], ("a", -200))


if __name__ == "__main__":
    unittest.main()
