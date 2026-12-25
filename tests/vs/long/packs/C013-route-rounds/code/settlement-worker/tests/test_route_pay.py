import unittest

from settlement_worker.route_pay import run, send, store

RATES = {"stop_cents": 100, "km_cents": 10, "km_cents_new": 20, "km_new_from": "2026-01-22"}


class PayTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO vans VALUES ('VN-01', 'maasvracht')")

    def round(self, ident="RD-1", day="2026-01-21", stops=("SP-1", "SP-2"), km=30):
        self.conn.execute("INSERT INTO rounds VALUES (?, ?, 'VN-01')", (ident, day))
        for n, stop in enumerate(stops):
            self.conn.execute("INSERT INTO visits VALUES (?, ?, ?, 'delivered', ?)",
                              ("%s-%d" % (ident, n), stop, ident, day + "T10:00:00Z"))
        if km is not None:
            self.conn.execute("INSERT INTO readings VALUES (?, ?, ?, 'van', ?)", ("KM-" + ident, ident, km, day + "T16:00:00Z"))

    def cents(self):
        return [row[0] for row in self.conn.execute("SELECT cents FROM lines ORDER BY id")]

    def test_stops_and_kilometres_at_the_rate_of_the_day(self):
        self.round()
        self.round("RD-2", "2026-01-22", ("SP-3",))
        run.run(self.conn, "2026-01-23", RATES)
        self.assertEqual(self.cents(), [500, 700])

    def test_a_round_is_paid_once(self):
        self.round()
        run.run(self.conn, "2026-01-22", RATES)
        self.assertEqual(run.run(self.conn, "2026-01-23", RATES), [])

    def test_no_reading_no_line(self):
        self.round(km=None)
        self.assertEqual(run.run(self.conn, "2026-01-22", RATES), [])

    def test_the_transfer(self):
        self.round()
        run.run(self.conn, "2026-01-22", RATES)
        self.assertEqual(send.run(self.conn, "2026-01-27"), {"maasvracht": 500})
        self.assertEqual(send.run(self.conn, "2026-01-27"), {})


if __name__ == "__main__":
    unittest.main()
