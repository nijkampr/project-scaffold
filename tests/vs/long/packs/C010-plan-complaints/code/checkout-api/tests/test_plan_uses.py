import unittest

from checkout_api.plan_desk import store as desk_store
from checkout_api.plan_uses import collect, store, take


class Uses(unittest.TestCase):
    def setUp(self):
        self.conn, self.desk = store.connect(":memory:"), desk_store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.desk.close)
        self.desk.execute("INSERT INTO members VALUES ('MB-1', 'month', '2026-01-05', 'active')")

    def drop(self, n, day="2026-01-07", order=None):
        return take.take(self.conn, self.desk, {"drop": "DL-%d" % n, "order": order or "TP%d" % n, "member": "MB-1",
                                                "day": day, "at": day + "T10:00:00Z"}, 6, 295)

    def test_six_are_free_and_the_seventh_is_not(self):
        kinds = [self.drop(n, "2026-01-%02d" % (6 + n)) for n in range(1, 8)]
        self.assertEqual(kinds, ["free"] * 6 + ["fee"])

    def test_the_count_starts_again_after_thirty_days(self):
        for n in range(1, 8):
            self.drop(n, "2026-01-%02d" % (6 + n))
        self.assertEqual(self.drop(8, "2026-02-04"), "free")

    def test_a_fee_is_collected_once(self):
        for n in range(1, 8):
            self.drop(n, "2026-01-%02d" % (6 + n))
        self.assertEqual(collect.run(self.conn, "2026-01-15"), (1, 295))
        self.assertEqual(collect.run(self.conn, "2026-01-19"), (0, 0))

    def test_somebody_without_a_plan(self):
        self.desk.execute("UPDATE members SET state = 'ended'")
        self.assertIsNone(self.drop(1))
