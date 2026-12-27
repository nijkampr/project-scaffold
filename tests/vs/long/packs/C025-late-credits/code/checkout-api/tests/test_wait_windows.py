import unittest

from checkout_api.wait_windows import store, take


def message(msg, by, starts, at):
    return {"msg": msg, "drop": "DL-1", "day": "2026-01-20", "by": by, "starts": starts,
            "ends": "%02d:00" % (int(starts[:2]) + 1), "at": at}


class Windows(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def window(self):
        return self.conn.execute("SELECT starts FROM windows").fetchone()[0]

    def test_the_planner_sets_it(self):
        take.take(self.conn, message("WM-1", "planner", "14:00", "2026-01-19T18:00:00Z"))
        self.assertEqual(self.window(), "14:00")

    def test_a_message_that_comes_twice(self):
        for _ in range(2):
            take.take(self.conn, message("WM-1", "planner", "14:00", "2026-01-19T18:00:00Z"))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0], 1)
