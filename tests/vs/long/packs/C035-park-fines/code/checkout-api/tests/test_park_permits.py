import unittest

from checkout_api.park_permits import check, store


class PermitsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def permit(self, state="granted", decided="2026-01-02"):
        self.conn.execute("INSERT INTO permits VALUES ('PV-1', 'utrecht', 'VA-101-K', '2026-01-05', '2026-01-30', '06:00', "
                          "'11:00', ?, ?, '2026-01-03')", (state, decided))

    def notice(self, clock, town="utrecht"):
        self.conn.execute("INSERT INTO seen VALUES ('PN-1', ?, 'VA-101-K', ?, '2026-01-30')", (town, "2026-01-27T%s:00Z" % clock))
        return check.run(self.conn, "2026-01-30")

    def test_a_notice_inside_the_window_is_objected_to(self):
        self.permit()
        self.assertEqual(self.notice("10:00"), ["PK-1"])
        self.assertEqual(check.run(self.conn, "2026-01-31"), [])

    def test_outside_the_window(self):
        self.permit()
        self.assertEqual(self.notice("11:30"), [])

    def test_a_permit_that_was_refused(self):
        self.permit(state="refused")
        self.assertEqual(self.notice("10:00"), [])

    def test_an_open_objection_is_sent_once(self):
        self.permit()
        self.notice("10:00")
        self.assertEqual(check.send(self.conn, "2026-02-04"), ["PK-1"])
        self.assertEqual(check.send(self.conn, "2026-02-11"), [])


if __name__ == "__main__":
    unittest.main()
