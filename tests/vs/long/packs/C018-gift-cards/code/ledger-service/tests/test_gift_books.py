import unittest

from ledger_service.gift_books import book, store

OTHERS = """CREATE TABLE cards (id TEXT PRIMARY KEY, seller TEXT, sold_on TEXT);
CREATE TABLE moves (id TEXT PRIMARY KEY, card TEXT, kind TEXT, cents INTEGER, order_no TEXT, ref TEXT, day TEXT);
CREATE TABLE sales (card TEXT PRIMARY KEY, seller TEXT, buyer TEXT, face_cents INTEGER, paid_cents INTEGER, day TEXT);
"""


class GiftBooksTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.others = store.connect(":memory:"), store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.others.close)
        self.others.executescript(OTHERS)

    def move(self, ident, card, kind, cents, ref):
        self.others.execute("INSERT OR IGNORE INTO cards VALUES (?, 'web', '2026-01-15')", (card,))
        self.others.execute("INSERT INTO moves VALUES (?, ?, ?, ?, NULL, ?, '2026-01-15')", (ident, card, kind, cents, ref))

    def booked(self):
        book.run(self.conn, self.others, self.others, "2026-01-16")
        return [(row["kind"], row["cents"]) for row in self.conn.execute("SELECT * FROM entries")]

    def test_a_sale_and_a_payment(self):
        self.others.execute("INSERT INTO sales VALUES ('GC-000001', 'web', 'private', 2500, 2500, '2026-01-15')")
        self.move("GM-1", "GC-000001", "load", 2500, "GC-000001")
        self.move("GM-2", "GC-000001", "hold", -900, "PM-1")
        self.assertEqual(self.booked(), [("load", 2500), ("hold", -900)])
        self.assertEqual(len(self.booked()), 2)


if __name__ == "__main__":
    unittest.main()
