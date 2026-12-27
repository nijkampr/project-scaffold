import unittest

from settlement_worker.fee_carriers import share, store


class FeeCarriers(unittest.TestCase):
    def test_one_share_for_an_order(self):
        conn = store.connect(":memory:")
        conn.execute("INSERT INTO vans VALUES ('DL-1', 'DF1', 'veldhof', '2026-01-20')")
        conn.execute("INSERT INTO vans VALUES ('DL-2', 'DF1', 'brandts', '2026-01-20')")
        self.assertEqual(share.run(conn, "2026-01-21"), ["DF1"])
        self.assertEqual(share.run(conn, "2026-01-22"), [])
