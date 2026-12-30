import sqlite3
import unittest

from settlement_worker import db, migrate, payouts

OLD = """CREATE TABLE payouts (payout_id TEXT PRIMARY KEY, bank TEXT NOT NULL, job TEXT NOT NULL,
merchant TEXT NOT NULL, amount_minor INTEGER NOT NULL, currency TEXT NOT NULL, run_date TEXT NOT NULL,
status TEXT NOT NULL DEFAULT 'sent')"""


class MigrateTest(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(OLD)

    def add(self, payout_id, job="J-0000abcd", amount=1250, status="sent", run_date="2026-02-03", currency="EUR",
            bank="noordbank"):
        self.conn.execute("INSERT INTO payouts VALUES (?, ?, ?, 'x', ?, ?, ?, ?)",
                          (payout_id, bank, job, amount, currency, run_date, status))

    def row(self, payout_id):
        return dict(self.conn.execute("SELECT * FROM payouts WHERE payout_id = ?", (payout_id,)).fetchone())

    def test_a_row_of_the_sheet(self):
        self.add("S-1", " j-0000ABCD ", 12.34, "PAID ", "18-02-2026", "\u20ac", "Noordbank ")
        self.assertEqual(migrate.run(self.conn), 1)
        row = self.row("S-1")
        self.assertEqual((row["job"], row["amount_minor"], row["status"], row["run_date"], row["currency"],
                          row["bank"], row["reference"]),
                         ("J-0000abcd", 1234, "paid", "2026-02-18", "EUR", "noordbank", "000000000000abcd"))

    def test_a_second_run_changes_nothing(self):
        self.add("S-1", amount=12.34)
        migrate.run(self.conn)
        first = self.row("S-1")
        self.assertEqual(migrate.run(self.conn), 0)
        self.assertEqual(self.row("S-1"), first)

    def test_a_payout_made_by_hand_has_no_reference(self):
        self.add("S-1", job="manual")
        migrate.run(self.conn)
        self.assertIsNone(self.row("S-1")["reference"])

    def test_a_dry_run_writes_nothing(self):
        self.add("S-1", amount=12.34)
        self.assertEqual(migrate.run(self.conn, dry_run=True), 1)
        self.assertEqual(self.row("S-1")["amount_minor"], 12.34)
        self.assertNotIn("reference", self.row("S-1"))

    def test_a_new_payout_gets_its_reference(self):
        conn = db.connect()
        payouts.record(conn, "P-1", "noordbank", "J-0000abcd", "x", 1, "EUR", "2026-03-24")
        self.assertEqual(conn.execute("SELECT reference FROM payouts").fetchone()[0], "000000000000abcd")


if __name__ == "__main__":
    unittest.main()
