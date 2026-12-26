import unittest

from settlement_worker.shelf_markdowns import mark, store


class ShelfMarkdownsTest(unittest.TestCase):
    def test_a_lot_near_its_date_is_marked_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO stock VALUES ('LT-1', 'utrecht', 'yoghurt', '2026-02-03', 9)")
        conn.execute("INSERT INTO stock VALUES ('LT-2', 'utrecht', 'yoghurt', '2026-02-09', 9)")
        self.assertEqual(mark.run(conn, "2026-02-02", 1, 30), ["LT-1"])
        self.assertEqual(mark.run(conn, "2026-02-02", 1, 30), [])


if __name__ == "__main__":
    unittest.main()
