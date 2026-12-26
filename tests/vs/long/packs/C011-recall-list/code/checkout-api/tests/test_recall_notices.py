import os
import tempfile
import unittest

from checkout_api.recall_holds import store as hold_store
from checkout_api.recall_notices import find, send, store


class NoticeTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.holds = os.path.join(folder.name, "holds.db")
        source = hold_store.connect(self.holds)
        source.execute("INSERT INTO holds VALUES ('in-1', 'A-101', 'L1', 'veenstra', 'Q-1', '2026-01-19T05:00:00Z', "
                       "'2026-01-21T00:20:00Z')")
        source.commit()
        source.close()
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def order(self, order_no, picked, hall="in-1", article="A-101"):
        self.conn.execute("INSERT INTO orders VALUES (?, 'C-1', ?, ?, ?, 'taken')",
                          (order_no, hall, picked[0], picked[0][:10]))
        self.conn.execute("INSERT INTO lines VALUES (?, ?, 2)", (order_no, article))
        for moment in picked:
            self.conn.execute("INSERT INTO picks VALUES (?, ?, 1, ?)", (order_no, article, moment))

    def warned(self):
        find.run(self.conn, "2026-01-21", self.holds)
        return [r[0] for r in self.conn.execute("SELECT order_no FROM notices ORDER BY order_no")]

    def test_who_had_it(self):
        self.order("TP1", ["2026-01-19T09:00:00Z"])
        self.order("TP2", ["2026-01-18T09:00:00Z"])
        self.order("TP3", ["2026-01-19T09:00:00Z"], hall="in-2")
        self.order("TP4", ["2026-01-19T09:00:00Z"], article="A-117")
        self.assertEqual(self.warned(), ["TP1"])

    def test_the_warnings_go_out_once(self):
        self.order("TP1", ["2026-01-19T09:00:00Z"])
        self.warned()
        self.assertEqual(send.send(self.conn, "2026-01-21"), 1)
        self.assertEqual(send.send(self.conn, "2026-01-21"), 0)


if __name__ == "__main__":
    unittest.main()
