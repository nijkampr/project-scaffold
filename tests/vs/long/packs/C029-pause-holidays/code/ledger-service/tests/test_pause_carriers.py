import sqlite3
import unittest

from ledger_service.pause_carriers import book, store

STANDING = "CREATE TABLE standing (customer TEXT, shop TEXT, hall TEXT, weekday INTEGER, hour INTEGER);"
CHARGES = "CREATE TABLE charges (id TEXT, customer TEXT, week TEXT, cents INTEGER, state TEXT, made TEXT);"
CREDITS = "CREATE TABLE credits (charge TEXT, cents INTEGER, made TEXT, who TEXT);"


def table(*scripts):
    """The store of another service, with only what this job reads."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("".join(scripts))
    return conn


class PauseCarriers(unittest.TestCase):
    def test_a_share_and_its_return(self):
        conn, charges, standing = store.connect(":memory:"), table(CHARGES, CREDITS), table(STANDING)
        standing.execute("INSERT INTO standing VALUES ('C-1', 'breda', 'utrecht', 2, 10)")
        charges.execute("INSERT INTO charges VALUES ('KF-1', 'C-1', '2026-02-09', 150, 'dropped', '2026-02-07')")
        book.book(conn, charges, standing, "2026-02-08")
        book.book(conn, charges, standing, "2026-02-08")
        self.assertEqual([tuple(r) for r in conn.execute("SELECT kind, cents FROM entries ORDER BY id")],
                         [("share", 40), ("back", -40)])


if __name__ == "__main__":
    unittest.main()
