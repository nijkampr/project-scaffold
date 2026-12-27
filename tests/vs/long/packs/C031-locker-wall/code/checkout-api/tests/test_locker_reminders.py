import unittest

from checkout_api.locker_reminders import remind, store


class ReminderTest(unittest.TestCase):
    def test_once_and_counted_from_the_first_scan(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO puts VALUES ('m-1', 'LP-1', 'W-01', 2, '2026-01-20T09:00:00Z')")
        conn.execute("INSERT INTO puts VALUES ('m-2', 'LP-1', 'W-02', 1, '2026-01-21T09:00:00Z')")
        self.assertEqual(remind.run(conn, "2026-01-22"), ["LP-1"])
        self.assertEqual(remind.run(conn, "2026-01-23"), [])
