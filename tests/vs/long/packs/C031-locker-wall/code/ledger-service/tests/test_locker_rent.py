import unittest

from ledger_service.locker_rent import count, store


class RentTest(unittest.TestCase):
    def test_every_message_is_billed(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        for n in (1, 2):
            conn.execute("INSERT INTO movements VALUES (?, 'W-01', 'kluiswand', 3, 7, '2026-01-20T09:00:0%dZ')" % n, ("m-%d" % n,))
        self.assertEqual(count.run(conn, "2026-01-21"), 1)
        self.assertEqual(tuple(conn.execute("SELECT movements, cents FROM costs").fetchone()), (2, 4))
