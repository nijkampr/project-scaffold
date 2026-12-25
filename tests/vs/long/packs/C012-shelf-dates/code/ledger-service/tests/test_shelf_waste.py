import unittest

from ledger_service.shelf_waste import count, store


class ShelfWasteTest(unittest.TestCase):
    def test_the_last_figure_of_a_lot_counts(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        for ident, packs, at in (("WR-1", 3, "2026-02-02T20:00:00Z"), ("WR-2", 4, "2026-02-02T21:00:00Z")):
            conn.execute("INSERT INTO reports VALUES (?, 'LT-1', 'utrecht', ?, ?)", (ident, packs, at))
        count.run(conn, "2026-02-02")
        self.assertEqual([r["packs"] for r in conn.execute("SELECT packs FROM waste")], [4])


if __name__ == "__main__":
    unittest.main()
