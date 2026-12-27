import unittest

from settlement_worker.locker_fees import collect, run, store


class FeesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def parcel(self, ident, done, *puts):
        self.conn.execute("INSERT INTO parcels VALUES (?, 'TL1', 'collected', ?)", (ident, done))
        for n, at in enumerate(puts):
            self.conn.execute("INSERT INTO puts VALUES (?, ?, 'W-01', 4, ?)", ("%s-%d" % (ident, n), ident, at))

    def fees(self):
        return [tuple(row) for row in self.conn.execute("SELECT parcel, days, cents, state FROM fees ORDER BY id")]

    def test_the_day_after_is_free(self):
        self.parcel("LP-1", "2026-01-21T21:00:00Z", "2026-01-20T09:00:00Z")
        self.parcel("LP-2", "2026-01-23T09:00:00Z", "2026-01-20T09:00:00Z")
        run.run(self.conn, "2026-01-24", 100)
        self.assertEqual(self.fees(), [("LP-2", 2, 200, "open")])

    def test_a_dutch_day_starts_an_hour_early_in_winter(self):
        self.parcel("LP-1", "2026-01-22T23:30:00Z", "2026-01-20T09:00:00Z")
        run.run(self.conn, "2026-01-24", 100)
        self.assertEqual(self.fees(), [("LP-1", 2, 200, "open")])

    def test_the_debit(self):
        self.parcel("LP-1", "2026-01-23T09:00:00Z", "2026-01-20T09:00:00Z")
        run.run(self.conn, "2026-01-24", 100)
        self.assertEqual(collect.run(self.conn, "2026-01-28"), 1)
