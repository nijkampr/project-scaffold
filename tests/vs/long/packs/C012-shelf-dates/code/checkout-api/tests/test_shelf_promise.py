import unittest

from checkout_api.shelf_promise import store, take

DAYS = {"dairy": 5, "meat": 4, "fish": 3, "bakery": 2, "meals": 4}


class ShelfPromiseTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO products VALUES ('yoghurt', 'dairy', 150)")

    def line(self, ident, **more):
        return dict({"line": ident, "order": "SO1", "product": "yoghurt", "hall": "utrecht", "packs": 2,
                     "day": "2026-01-20"}, **more)

    def row(self, ident, *names):
        row = self.conn.execute("SELECT * FROM lines WHERE id = ?", (ident,)).fetchone()
        return [row[name] for name in names]

    def test_a_line_has_the_promise_of_its_group(self):
        take.take(self.conn, self.line("OL-1"), DAYS, 30)
        self.assertEqual(self.row("OL-1", "promise_days", "cents", "marked"), [5, 300, 0])

    def test_marked_down_is_cheaper(self):
        take.take(self.conn, self.line("OL-1", marked=True), DAYS, 30)
        self.assertEqual(self.row("OL-1", "unit_cents", "marked"), [105, 1])

    def test_a_line_that_is_sent_twice_is_written_once(self):
        self.assertTrue(take.take(self.conn, self.line("OL-1"), DAYS, 30))
        self.assertFalse(take.take(self.conn, self.line("OL-1"), DAYS, 30))


if __name__ == "__main__":
    unittest.main()
