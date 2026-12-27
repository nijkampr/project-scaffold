import os
import tempfile
import unittest

from checkout_api.age_door import intake, store


class Door(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.conn = store.connect(os.path.join(folder.name, "a.db"))
        self.addCleanup(self.conn.close)
        for ident in ("DL-1", "DL-2"):
            self.conn.execute("INSERT INTO drops VALUES (?, 'TA1', ?, 'R-1', '3511AA-1', '2026-01-21')", (ident, "CU-" + ident))

    def take(self, msg, drop="DL-1", result="ok", at="2026-01-21T10:00:00Z"):
        return intake.take(self.conn, {"msg": msg, "drop": drop, "result": result, "at": at, "app": "4.2"})

    def results(self):
        return [tuple(row) for row in self.conn.execute("SELECT drop_id, result, by FROM checks ORDER BY drop_id")]

    def test_the_answer_at_the_door_is_written(self):
        self.take("HM-1", result="refused")
        self.assertEqual(self.results(), [("DL-1", "refused", "HM-1")])

    def test_a_drop_without_a_check_goes_back(self):
        self.take("HM-1")
        self.assertEqual(intake.close(self.conn, "2026-01-21"), ["DL-2"])
        self.assertEqual(self.results(), [("DL-1", "ok", "HM-1"), ("DL-2", "refused", "close")])

    def test_an_unknown_drop_is_not_written(self):
        self.assertFalse(self.take("HM-1", drop="DL-9"))
