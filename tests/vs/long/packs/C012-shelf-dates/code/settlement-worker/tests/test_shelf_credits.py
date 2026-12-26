import unittest

from settlement_worker.shelf_credits import door, run, send, store
from settlement_worker.shelf_picks import store as pick_store


class ShelfCreditsTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.picks = store.connect(":memory:"), pick_store.connect(":memory:")
        self.lines = pick_store.connect(":memory:")
        self.lines.execute("CREATE TABLE lines (id TEXT, cents INTEGER, packs INTEGER, unit_cents INTEGER, "
                           "promise_days INTEGER, marked INTEGER)")
        for conn in (self.conn, self.picks, self.lines):
            self.addCleanup(conn.close)
        self.conn.execute("INSERT INTO parcels VALUES ('PB-1', 'SO1', 'utrecht')")

    def line(self, ident="OL-1", promise=5, marked=0):
        self.lines.execute("INSERT INTO lines VALUES (?, 300, 2, 150, ?, ?)", (ident, promise, marked))

    def scan(self, line="OL-1", bb="2026-02-05", msg="SM-1", number=1, packs=2):
        self.picks.execute("INSERT INTO scans VALUES (?, ?, ?, 'PB-1', 'LT-1', ?, ?, 'x')",
                           ("PK-%d" % number, msg, line, packs, bb))

    def at_the_door(self, msg="DM-1", result="door", day="2026-02-02"):
        door.take(self.conn, {"msg": msg, "parcel": "PB-1", "order": "SO1", "result": result, "at": day + "T12:00:00Z"})

    def cents(self):
        run.run(self.conn, "2026-02-09", self.lines, self.picks)
        return [row["cents"] for row in self.conn.execute("SELECT cents FROM credits")]

    def test_a_near_date_is_paid_back(self):
        self.line()
        self.scan()
        self.at_the_door()
        self.assertEqual(self.cents(), [300])

    def test_as_many_days_as_promised_is_fine(self):
        self.line()
        self.scan(bb="2026-02-07")
        self.at_the_door()
        self.assertEqual(self.cents(), [])

    def test_marked_down_gets_nothing(self):
        self.line(marked=1)
        self.scan()
        self.at_the_door()
        self.assertEqual(self.cents(), [])

    def test_open_credits_are_sent_once(self):
        self.line()
        self.scan()
        self.at_the_door()
        self.cents()
        self.assertEqual(send.send(self.conn, "2026-02-09"), (1, 300))
        self.assertEqual(send.send(self.conn, "2026-02-16"), (0, 0))


if __name__ == "__main__":
    unittest.main()
