import unittest

from ledger_service.route_green import count, store


class GreenTest(unittest.TestCase):
    def test_the_first_reading_of_the_van(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        for ident, km, source in (("KM-1", 40, "van"), ("KM-2", 43, "van"), ("KM-3", 50, "office")):
            conn.execute("INSERT INTO readings VALUES (?, 'RD-1', ?, ?, '2026-01-20T16:00:00Z')", (ident, km, source))
        self.assertEqual(count.run(conn, "2026-01-20"), 1)
        self.assertEqual([tuple(r) for r in conn.execute("SELECT km FROM driven")], [(40,)])


if __name__ == "__main__":
    unittest.main()
