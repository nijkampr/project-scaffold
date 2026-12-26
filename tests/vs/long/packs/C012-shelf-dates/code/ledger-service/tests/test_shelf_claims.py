import unittest

from ledger_service.shelf_claims import claim, store


class ShelfClaimsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def arrived(self, ident, note, bb):
        self.conn.execute("INSERT INTO arrivals VALUES (?, ?, 'lindhoeve', 'yoghurt', 10, 90, ?, '2026-02-02')",
                          (ident, note, bb))

    def test_too_few_days_is_claimed_once(self):
        self.arrived("AR-1", "DN-1", "2026-02-05")
        self.arrived("AR-2", "DN-2", "2026-02-20")
        self.assertEqual(len(claim.run(self.conn, "2026-02-02", 6)), 1)
        self.assertEqual(claim.run(self.conn, "2026-02-03", 6), [])


if __name__ == "__main__":
    unittest.main()
