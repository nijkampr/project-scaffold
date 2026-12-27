import sqlite3
import unittest

from ledger_service.shift_fund import run, store

CONFIG = {"carriers": ["brandts"], "per_mille": 20}


class Fund(unittest.TestCase):
    def test_a_share_of_the_lines_of_a_carrier_in_it(self):
        conn, pay = store.connect(":memory:"), sqlite3.connect(":memory:")
        pay.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        self.addCleanup(pay.close)
        pay.execute("CREATE TABLE lines (id, driver, carrier, day, from_at, cents, made_on, corrects)")
        for ident, carrier in (("PL-1", "brandts"), ("PL-2", "veldhof")):
            pay.execute("INSERT INTO lines VALUES (?, 'DR-1', ?, '2026-01-20', '2026-01-20T07:00:00Z', 10000, '2026-01-21', "
                        "NULL)", (ident, carrier))
        self.assertEqual(run.run(conn, pay, "2026-01-21", CONFIG), 1)
        self.assertEqual(run.run(conn, pay, "2026-01-22", CONFIG), 0)
        self.assertEqual(conn.execute("SELECT cents FROM contributions").fetchone()[0], 200)
