import sqlite3
import unittest

from ledger_service.shelf_books import book, statement, store

# the tables of the store of the credits, as far as the books read them
CREDITS = """
CREATE TABLE credits (id TEXT PRIMARY KEY, order_no TEXT, parcel TEXT, hall TEXT, cents INTEGER, state TEXT,
    made_on TEXT, sent_on TEXT, corrects TEXT);
CREATE TABLE write_offs (credit TEXT PRIMARY KEY, cents INTEGER, day TEXT);
"""


class ShelfBooksTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.credits = store.connect(":memory:"), sqlite3.connect(":memory:")
        self.credits.row_factory = sqlite3.Row
        self.credits.executescript(CREDITS)
        self.addCleanup(self.conn.close)
        self.addCleanup(self.credits.close)

    def credit(self, ident, order, cents=300):
        self.credits.execute("INSERT INTO credits VALUES (?, ?, 'PB-1', 'utrecht', ?, 'open', '2026-02-03', NULL, NULL)",
                             (ident, order, cents))

    def booked(self):
        return [(r["kind"], r["ref"], r["cents"]) for r in self.conn.execute("SELECT * FROM entries ORDER BY rowid")]

    def test_a_credit_is_taken_off_the_hall(self):
        self.credit("SC-1", "SO1")
        book.run(self.conn, "2026-02-03", self.credits)
        self.assertEqual(self.booked(), [("credit", "SC-1", -300)])

    def test_a_statement_per_hall(self):
        self.credit("SC-1", "SO1")
        book.run(self.conn, "2026-02-03", self.credits)
        self.assertEqual(statement.close(self.conn, "2026-02-09"), ["HS-utrecht-20260202"])


if __name__ == "__main__":
    unittest.main()
