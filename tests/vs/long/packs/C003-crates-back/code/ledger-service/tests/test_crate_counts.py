import unittest

from ledger_service.crate_counts import count, store


class CrateCountsTest(unittest.TestCase):
    def test_each_movement_counts_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        for ref, crates in (("R-1", 2), ("R-2", 1)):
            conn.execute("INSERT INTO movements (ref, size, crates, at) VALUES (?, 'big', ?, '2026-01-20T10:00:00Z')",
                         (ref, crates))
        self.assertEqual(count.run(conn, "2026-01-20"), {"big": 3})
        self.assertEqual(count.run(conn, "2026-01-21"), {})


if __name__ == "__main__":
    unittest.main()
