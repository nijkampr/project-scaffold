import os
import tempfile
import unittest

from checkout_api.age_counter import counter, store


class Counter(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.conn = store.connect(os.path.join(folder.name, "a.db"))
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO pickups VALUES ('PU-1', 'TA1', 'P-1', '2026-01-21')")

    def take(self, msg, result="ok"):
        return counter.take(self.conn, {"msg": msg, "pickup": "PU-1", "result": result, "at": "2026-01-21T10:00:00Z"})

    def test_the_answer_at_the_counter_is_written(self):
        self.take("HC-1", "refused")
        self.assertEqual(tuple(self.conn.execute("SELECT result, by FROM checks").fetchone()), ("refused", "HC-1"))
