import os
import tempfile
import unittest

from checkout_api.recall_holds import hold, store
from checkout_api.recall_intake import store as intake_store


class HoldTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.intake = os.path.join(folder.name, "intake.db")
        source = intake_store.connect(self.intake)
        source.execute("INSERT INTO lots VALUES ('veenstra', 'Q-1', 'A-101', 'L1', '2026-01-20T14:00:00Z')")
        source.commit()
        source.close()
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def delivery(self, ident, hall, article="A-101", lot="L1", at="2026-01-19T05:00:00Z"):
        self.conn.execute("INSERT INTO deliveries VALUES (?, ?, ?, ?, 40, ?)", (ident, hall, article, lot, at))

    def test_each_hall_that_had_it(self):
        self.delivery("DL-1", "in-1")
        self.delivery("DL-2", "in-2")
        self.delivery("DL-3", "in-2", article="A-117")
        self.assertEqual(hold.run(self.conn, "2026-01-21", self.intake),
                         [("in-1", "A-101", "L1"), ("in-2", "A-101", "L1")])

    def test_the_hold_knows_when_it_came_and_is_put_on_once(self):
        self.delivery("DL-1", "in-1")
        hold.run(self.conn, "2026-01-21", self.intake)
        self.assertEqual(hold.run(self.conn, "2026-01-22", self.intake), [])
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT on_at, since FROM holds")],
                         [("2026-01-19T05:00:00Z", "2026-01-21T00:20:00Z")])


if __name__ == "__main__":
    unittest.main()
