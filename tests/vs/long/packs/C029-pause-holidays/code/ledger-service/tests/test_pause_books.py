import sqlite3
import unittest

from ledger_service.pause_books import book, store

STANDING = "CREATE TABLE standing (customer TEXT, shop TEXT, hall TEXT, weekday INTEGER, hour INTEGER);"
CHARGES = "CREATE TABLE charges (id TEXT, customer TEXT, week TEXT, cents INTEGER, state TEXT, made TEXT);"
CREDITS = "CREATE TABLE credits (charge TEXT, cents INTEGER, made TEXT, who TEXT);"


def table(*scripts):
    """The store of another service, with only what this job reads."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("".join(scripts))
    return conn


class PauseBooks(unittest.TestCase):
    def setUp(self):
        self.conn, self.fees, self.standing = store.connect(":memory:"), table(CHARGES, CREDITS), table(STANDING)
        self.standing.execute("INSERT INTO standing VALUES ('C-1', 'breda', 'utrecht', 2, 10)")

    def test_a_fee_and_its_credit(self):
        self.fees.execute("INSERT INTO charges VALUES ('KF-1', 'C-1', '2026-02-09', 150, 'collected', '2026-02-07')")
        book.book(self.conn, self.fees, self.standing, "2026-02-07")
        self.fees.execute("INSERT INTO credits VALUES ('KF-1', 150, '2026-02-08', 'run')")
        book.book(self.conn, self.fees, self.standing, "2026-02-08")
        book.book(self.conn, self.fees, self.standing, "2026-02-08")
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT kind, cents FROM entries ORDER BY id")],
                         [("fee", 150), ("back", -150)])


if __name__ == "__main__":
    unittest.main()
