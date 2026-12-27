import unittest

from checkout_api.park_notices import match, store, vans

DAY = "2026-01-27"


class NoticesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def say(self, kind, clock, **more):
        return vans.message(self.conn, dict({"kind": kind, "round": "RD-01", "day": DAY, "at": "%sT%s:00Z" % (DAY, clock)}, **more))

    def notice(self, plate, clock):
        self.conn.execute("INSERT INTO notices (id, town, ref, plate, at, cents, lower, dated, came_on) VALUES "
                          "('PN-1', 'utrecht', 'UT-1', ?, ?, 7000, 4900, '2026-01-29', '2026-01-30')",
                          (plate, "%sT%s:00Z" % (DAY, clock)))
        match.run(self.conn, "2026-01-30")
        return self.conn.execute("SELECT carrier FROM notices").fetchone()[0]

    def test_a_notice_goes_to_the_round_that_had_the_van(self):
        self.say("taken", "07:00", plate="VA-101-K", carrier="veldhof")
        self.say("left", "07:20")
        self.say("returned", "15:00")
        self.assertEqual(self.notice("VA-101-K", "10:00"), "veldhof")

    def test_nobody_had_it_at_night(self):
        self.say("taken", "07:00", plate="VA-101-K", carrier="veldhof")
        self.say("returned", "15:00")
        self.assertEqual(self.notice("VA-101-K", "23:00"), "")


if __name__ == "__main__":
    unittest.main()
