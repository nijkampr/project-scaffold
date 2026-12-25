import unittest

from settlement_worker.deal_claims import intake, run, send, store


class DealClaimsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO shops VALUES ('delft', 'utrecht')")
        self.conn.execute("INSERT INTO shares VALUES ('DL-1', 'utrecht', 20)")

    def take(self):
        intake.take(self.conn, {"msg": "PM-1", "order": "NW1", "sku": "SKU-1", "deal": "DL-1", "units": 3, "shop": "delft",
                                "hall": "utrecht", "day": "2026-01-20"})

    def test_a_claim_per_line_and_once(self):
        self.take()
        self.take()
        self.assertEqual(len(run.run(self.conn, "2026-01-21", store.next_id)), 1)
        self.assertEqual(run.run(self.conn, "2026-01-22", store.next_id), [])
        self.assertEqual(send.send(self.conn, "2026-01-26"), (1, 60))
