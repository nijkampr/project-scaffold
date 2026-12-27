import unittest

from checkout_api.locker_extend import extend, store


class ExtendTest(unittest.TestCase):
    def test_a_day_more(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO walls VALUES ('W-01', 'kluiswand')")
        conn.execute("INSERT INTO parcels VALUES ('LP-1', 'TL1', 'W-01', '2026-01-22T09:00:00Z')")
        extend.add(conn, "LP-1", 24, "Ilse Brouwer", "2026-01-21T10:00:00Z")
        self.assertEqual(tuple(conn.execute("SELECT until FROM pushes").fetchone()), ("2026-01-23T09:00:00Z",))
