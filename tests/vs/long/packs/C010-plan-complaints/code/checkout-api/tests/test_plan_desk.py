import sqlite3
import unittest

from checkout_api.plan_desk import changes, store


class Desk(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO members VALUES ('MB-1', 'month', '2026-01-05', 'active')")

    def take(self, msg, kind, tapped, at=None):
        return changes.take(self.conn, {"msg": msg, "member": "MB-1", "kind": kind, "tapped": tapped, "at": at or tapped})

    def test_pause_and_resume(self):
        self.assertEqual(self.take("PA-1", "pause", "2026-01-06T10:00:00Z"), "paused")
        self.assertEqual(self.take("PA-2", "resume", "2026-01-07T10:00:00Z"), "active")

    def test_a_message_that_comes_twice(self):
        self.take("PA-1", "end", "2026-01-06T10:00:00Z")
        self.assertIsNone(self.take("PA-1", "end", "2026-01-06T10:00:00Z"))
