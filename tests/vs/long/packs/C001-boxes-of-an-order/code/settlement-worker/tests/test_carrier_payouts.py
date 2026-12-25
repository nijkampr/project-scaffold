import unittest

from settlement_worker.carrier_payouts import build, send, store

DAY = "2026-01-13"


def scan(conn, depot, *codes):
    start = conn.execute("SELECT COUNT(*) FROM scans").fetchone()[0]
    for number, code in enumerate(codes, start + 1):
        conn.execute("INSERT INTO scans VALUES (?, ?, ?, 'T1', ?, ?)", ("S-%d" % number, depot, DAY, code, DAY + "T08:00:00Z"))


class CarrierPayoutsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_payout_per_depot(self):
        scan(self.conn, "ams", "TC10000001", "TC10000002")
        scan(self.conn, "lis", "TC10000003")
        rows = build.run(self.conn, DAY, {"ams": 142, "bru": 138, "lis": 135})
        self.assertEqual([(r["id"], r["parcels"], r["amount_cents"]) for r in rows],
                         [("CP-ams-20260113", 2, 284), ("CP-lis-20260113", 1, 135)])

    def test_an_open_payout_is_made_again_at_its_own_rate(self):
        scan(self.conn, "ams", "TC10000001")
        build.run(self.conn, DAY, {"ams": 142})
        scan(self.conn, "ams", "TC10000002")
        self.assertEqual(build.build(self.conn, "ams", DAY, 150)["amount_cents"], 284)

    def test_a_sent_payout_is_corrected_with_the_next_transfer(self):
        scan(self.conn, "ams", "TC10000001")
        build.run(self.conn, DAY, {"ams": 142})
        self.assertEqual(send.send(self.conn, "2026-01-19"), {"ams": 142})
        scan(self.conn, "ams", "TC10000002")
        self.assertEqual(build.build(self.conn, "ams", DAY, 142)["parcels"], 1)
        send.correct(self.conn, "CP-ams-20260113", 1, 142, "a late scan")
        self.assertEqual(send.send(self.conn, "2026-01-26"), {"ams": 142})
        self.assertEqual(send.send(self.conn, "2026-02-02"), {})


if __name__ == "__main__":
    unittest.main()
