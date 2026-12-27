import unittest

from checkout_api.locker_codes import events, expire, store

PUT = {"type": "put", "msg": "m-1", "parcel": "LP-1", "order": "TL1", "shop": "hoorn", "wall": "W-01", "box": 3,
       "kind": "dry", "cents": 2400, "at": "2026-01-20T09:00:00Z"}


class CodesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO walls VALUES ('W-01', 'kluiswand', 'station')")

    def take(self, **more):
        events.take(self.conn, dict(PUT, **more))

    def row(self, sql):
        return tuple(self.conn.execute(sql).fetchone())

    def test_a_parcel_waits_for_two_days(self):
        self.take()
        self.assertEqual(self.row("SELECT until, state FROM parcels"), ("2026-01-22T09:00:00Z", "waiting"))
        self.assertEqual(self.row("SELECT wall, until FROM pushes"), ("W-01", "2026-01-22T09:00:00Z"))

    def test_an_opened_box_is_picked_up(self):
        self.take()
        self.take(type="opened", msg="m-2", at="2026-01-20T17:00:00Z")
        self.assertEqual(self.row("SELECT state, done_at FROM parcels"), ("collected", "2026-01-20T17:00:00Z"))

    def test_what_stays_runs_out(self):
        self.take()
        self.assertEqual(expire.run(self.conn, "2026-01-22"), 0)
        self.assertEqual(expire.run(self.conn, "2026-01-23"), 1)
