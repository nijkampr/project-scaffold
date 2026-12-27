import unittest

from settlement_worker.swap_carriers import run, store


class SwapCarriersTest(unittest.TestCase):
    def test_the_carrier_of_a_district(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO carriers VALUES ('3511', 'veerkamp', '2026-01-01')")
        self.assertEqual(run.carrier_of(conn, "3511AB-1", "2026-01-20"), "veerkamp")
        self.assertIsNone(run.carrier_of(conn, "3599AB-1", "2026-01-20"))


if __name__ == "__main__":
    unittest.main()
