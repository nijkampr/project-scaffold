import unittest

from settlement_worker.damage_claims import feed, run, send, store


class Claims(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO contracts (carrier, from_day, cap_cents) VALUES ('brandts', '2026-01-01', 1500)")

    def damage(self, report="DR-1", value=400, in_time=1):
        feed.take(self.conn, {"report": report, "order": "TR100001", "carrier": "brandts", "delivered_day": "2026-01-20",
                              "value_cents": value, "in_time": in_time, "day": "2026-01-20"})

    def claimed(self):
        return [tuple(row) for row in self.conn.execute("SELECT report, cents FROM claims ORDER BY id")]

    def test_one_claim_for_a_report(self):
        self.damage()
        run.run(self.conn, "2026-01-21")
        run.run(self.conn, "2026-01-22")
        self.assertEqual(self.claimed(), [("DR-1", 400)])

    def test_never_more_than_the_cap(self):
        self.damage(value=4000)
        run.run(self.conn, "2026-01-21")
        self.assertEqual(self.claimed(), [("DR-1", 1500)])

    def test_a_late_report_is_not_claimed(self):
        self.damage(in_time=0)
        run.run(self.conn, "2026-01-21")
        self.assertEqual(self.claimed(), [])

    def test_claims_are_sent_once(self):
        self.damage()
        run.run(self.conn, "2026-01-21")
        self.assertEqual((send.run(self.conn, "2026-01-26"), send.run(self.conn, "2026-02-02")), (1, 0))


if __name__ == "__main__":
    unittest.main()
