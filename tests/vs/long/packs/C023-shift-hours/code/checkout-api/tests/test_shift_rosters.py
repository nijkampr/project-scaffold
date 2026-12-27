import unittest

from checkout_api.shift_rosters import remind, store


class Rosters(unittest.TestCase):
    def test_one_reminder_a_roster(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO rosters VALUES ('RS-1', 'DR-1', '2026-01-21', '07:00', '15:00')")
        self.assertEqual(remind.run(conn, "2026-01-21"), 1)
        self.assertEqual(remind.run(conn, "2026-01-21"), 0)
