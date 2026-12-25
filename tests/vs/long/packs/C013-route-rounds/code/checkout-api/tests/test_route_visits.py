import unittest

from checkout_api.route_visits import again, store, take

DAY = "2026-01-27"


class VisitsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO rounds VALUES ('RD-1', ?, 'VN-01', '08:00')", (DAY,))
        self.conn.execute("INSERT INTO stops VALUES ('SP-1', 'RD-1', 'TV000001', 'open')")

    def ring(self, msg="VM-1", result="delivered", stop="SP-1"):
        return take.take(self.conn, {"msg": msg, "van": "VN-01", "stop": stop, "result": result, "at": DAY + "T09:00:00Z"})

    def test_a_ring_gives_the_stop_its_state(self):
        self.assertEqual(self.ring(), "RD-1")
        self.assertEqual(self.conn.execute("SELECT state FROM stops").fetchone()[0], "delivered")

    def test_a_message_that_comes_twice(self):
        self.assertEqual([self.ring(), self.ring()], ["RD-1", None])

    def test_a_label_that_is_not_known(self):
        self.assertIsNone(self.ring(stop="SP-9"))

    def test_where_nobody_opened_a_van_goes_again(self):
        self.ring(result="nobody")
        self.assertEqual(again.run(self.conn, DAY), ["SP-1"])
        self.assertEqual(again.run(self.conn, DAY), [])


if __name__ == "__main__":
    unittest.main()
