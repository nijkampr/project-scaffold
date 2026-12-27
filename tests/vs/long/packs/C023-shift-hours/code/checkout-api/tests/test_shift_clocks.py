import unittest

from checkout_api.shift_clocks import close, store, take


class Clocks(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO drivers VALUES ('DR-1', 'Ada', 'veldhof')")
        self.number = 0

    def tap(self, badge, kind, at, name="DR-1"):
        self.number += 1
        take.take(self.conn, {"type": "tap", "tap": "TP-%d" % self.number, "terminal": "g-1", "badge": badge, "name": name,
                              "kind": kind, "at": at})

    def stints(self):
        return [tuple(row) for row in self.conn.execute("SELECT driver, start, end FROM stints ORDER BY start")]

    def test_a_stint_of_two_taps(self):
        self.tap("B-1", "in", "2026-01-20T07:00:00Z")
        self.tap("B-1", "out", "2026-01-20T15:00:00Z")
        close.run(self.conn, "2026-01-21")
        self.assertEqual(self.stints(), [("DR-1", "2026-01-20T07:00:00Z", "2026-01-20T15:00:00Z")])

    def test_a_tap_alone_waits(self):
        self.tap("B-1", "in", "2026-01-20T07:00:00Z")
        self.assertEqual(close.run(self.conn, "2026-01-21"), [])
