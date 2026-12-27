import unittest

from settlement_worker.fuel_cards import intake, store


class Test(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def fill(self):
        return {"id": "TP-1", "plate": "FV-101", "day": "2026-01-20", "cents": 6000, "millilitres": 35000}

    def test_a_fill_is_kept_once_with_the_carrier_of_the_van(self):
        self.conn.execute("INSERT INTO vans (plate, carrier) VALUES ('FV-101', 'brandts')")
        self.assertEqual(intake.take(self.conn, self.fill()), "TP-1")
        self.assertIsNone(intake.take(self.conn, self.fill()))
        self.assertEqual(self.conn.execute("SELECT carrier FROM fills").fetchone()[0], "brandts")

if __name__ == "__main__":
    unittest.main()
