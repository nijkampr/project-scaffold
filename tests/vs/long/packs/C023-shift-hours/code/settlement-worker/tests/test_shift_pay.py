import sqlite3
import unittest

from settlement_worker.shift_pay import run, send, store

CONFIG = {"meal_minutes": 570, "meal_cents": 700}


class Pay(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.clocks = sqlite3.connect(":memory:")
        self.clocks.row_factory = sqlite3.Row
        self.addCleanup(self.conn.close)
        self.addCleanup(self.clocks.close)
        self.clocks.executescript("CREATE TABLE drivers (id, name, carrier); CREATE TABLE stints (id, driver, day, start, end, "
                                  "state, closed_by); INSERT INTO drivers VALUES ('DR-1', 'Ada', 'veldhof');")
        self.conn.execute("INSERT INTO rates VALUES ('veldhof', 2400, '2025-12-20')")

    def worked(self, start, end, day="2026-01-20"):
        self.clocks.execute("INSERT INTO stints VALUES ('ST-1', 'DR-1', ?, ?, ?, 'ok', 'taps')",
                            (day, "%sT%s:00Z" % (day, start), "%sT%s:00Z" % (day, end)))

    def lines(self):
        return [tuple(row) for row in self.conn.execute("SELECT minutes, cents FROM lines ORDER BY id")]

    def test_whole_quarters(self):
        self.worked("07:00", "11:11")
        run.run(self.conn, self.clocks, "2026-01-21", CONFIG)
        self.assertEqual(self.lines(), [(240, 9600)])

    def test_a_stint_is_paid_once(self):
        self.worked("07:00", "11:00")
        run.run(self.conn, self.clocks, "2026-01-21", CONFIG)
        self.assertEqual(run.run(self.conn, self.clocks, "2026-01-22", CONFIG), [])

    def test_a_long_shift_has_meal_money(self):
        self.worked("06:00", "17:00")
        run.run(self.conn, self.clocks, "2026-01-21", CONFIG)
        self.assertEqual(self.conn.execute("SELECT SUM(cents) FROM meals").fetchone()[0], 700)

    def test_the_transfer(self):
        self.worked("07:00", "11:00")
        run.run(self.conn, self.clocks, "2026-01-21", CONFIG)
        self.assertEqual(send.send(self.conn, "2026-01-27"), {"veldhof": 9600})
