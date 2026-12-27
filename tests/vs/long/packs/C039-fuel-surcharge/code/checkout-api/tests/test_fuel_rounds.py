import unittest

from checkout_api.fuel_rounds import intake, store


class Test(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def van(self, plate="FV-101", carrier="brandts"):
        self.conn.execute("INSERT INTO vans (plate, carrier) VALUES (?, ?)", (plate, carrier))

    def message(self, msg="VM-1", round_="FR-1", plate="FV-101", odo=64, gps=66):
        return {"msg": msg, "round": round_, "plate": plate, "hall": "utrecht", "at": "2026-01-20T15:00:00Z",
                "odo_km": odo, "gps_km": gps}

    def test_a_round_has_the_carrier_of_the_van_and_the_odometer_distance(self):
        self.van()
        self.assertEqual(intake.take(self.conn, self.message()), "FR-1")
        self.assertEqual(tuple(self.conn.execute("SELECT carrier, km FROM rounds").fetchone()), ("brandts", 64))

    def test_a_message_that_comes_twice_is_taken_once(self):
        self.van()
        intake.take(self.conn, self.message())
        self.assertIsNone(intake.take(self.conn, self.message()))

if __name__ == "__main__":
    unittest.main()
