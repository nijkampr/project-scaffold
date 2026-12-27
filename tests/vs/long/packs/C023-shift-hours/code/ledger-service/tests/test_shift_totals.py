import sqlite3
import unittest

from ledger_service.shift_totals import count, store


class Totals(unittest.TestCase):
    def test_the_minutes_of_a_day(self):
        conn, clocks = store.connect(":memory:"), sqlite3.connect(":memory:")
        clocks.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        self.addCleanup(clocks.close)
        clocks.execute("CREATE TABLE stints (id, driver, day, start, end, state, closed_by)")
        for start, end in (("07:00", "09:00"), ("10:00", "11:00")):
            clocks.execute("INSERT INTO stints VALUES ('ST-1', 'DR-1', '2026-01-20', ?, ?, 'ok', 'taps')",
                           ("2026-01-20T%s:00Z" % start, "2026-01-20T%s:00Z" % end))
        self.assertEqual(count.run(conn, clocks, "2026-01-21"), 1)
        self.assertEqual(count.run(conn, clocks, "2026-01-22"), 0)
        self.assertEqual(conn.execute("SELECT minutes FROM totals").fetchone()[0], 180)
