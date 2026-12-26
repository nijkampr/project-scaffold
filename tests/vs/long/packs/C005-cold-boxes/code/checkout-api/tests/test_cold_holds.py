import unittest

from checkout_api.cold_holds import intake, judge, quality, store


class ColdHolds(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.pack("TC1", "KB-01", "2026-01-20T06:30:00Z")

    def tearDown(self):
        self.conn.close()

    def pack(self, order, box, at):
        self.conn.execute("INSERT INTO packings VALUES (?, ?, 'h-1', 'assen', 'am', ?, ?)", (order, box, at[:10], at))

    def read(self, number, temp, measured, received=None, box="KB-01"):
        return intake.take(self.conn, {"reading": "RD-%d" % number, "logger": "LG-101", "box": box, "temp": temp,
                                       "measured": measured}, received or measured)

    def minutes(self, many, temp=95, first=0):
        for n in range(first, first + many):
            self.read(n, temp, "2026-01-20T08:%02d:00Z" % (n % 60))

    def test_a_reading_goes_to_the_packing_of_the_box(self):
        self.assertEqual(self.read(1, 40, "2026-01-20T08:00:00Z"), "TC1")

    def test_a_reading_that_comes_twice(self):
        self.read(1, 40, "2026-01-20T08:00:00Z")
        self.assertIsNone(self.read(1, 40, "2026-01-20T08:00:00Z"))

    def test_a_box_that_was_warm(self):
        self.minutes(40)
        self.assertEqual(judge.run(self.conn, "2026-01-20", 80), ["TC1"])
        self.assertEqual(judge.run(self.conn, "2026-01-20", 80), [])

    def test_a_box_that_was_opened_a_few_times(self):
        self.minutes(10)
        self.assertEqual(judge.run(self.conn, "2026-01-20", 80), [])

    def test_quality_releases_and_holds(self):
        self.minutes(40)
        judge.run(self.conn, "2026-01-20", 80)
        self.assertTrue(quality.release(self.conn, "TC1", "Sanne de Wit", "2026-01-20"))
        self.assertFalse(quality.release(self.conn, "TC1", "Sanne de Wit", "2026-01-20"))
        self.assertFalse(quality.hold(self.conn, "TC1", "Sanne de Wit"))


if __name__ == "__main__":
    unittest.main()
