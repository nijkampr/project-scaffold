import unittest

from checkout_api.subst_picks import pick, store


class SubstPicksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def message(self, msg="PM-1", order_no="GR100001", sub_packs=1):
        return {"msg": msg, "order_no": order_no, "line": 1, "hall": "utr", "article": "yoghurt-1kg", "supplier": "veldkamp",
                "packs": 2, "short": 1, "cents_each": 290, "sub_article": "skyr-1kg", "sub_packs": sub_packs,
                "sub_cents_each": 340, "at": "2026-01-20T09:00:00Z"}

    def row(self, ident):
        return self.conn.execute("SELECT * FROM picks WHERE id = ?", (ident,)).fetchone()

    def test_no_choice_is_capped(self):
        self.assertEqual(self.row(pick.take(self.conn, self.message()))["rule"], "capped")

    def test_nothing_goes_in_when_he_wants_nothing(self):
        pick.choose(self.conn, "GR100001", "none", "2026-01-19T18:00:00Z")
        row = self.row(pick.take(self.conn, self.message()))
        self.assertEqual((row["rule"], row["sub_packs"], row["sub_article"]), ("none", 0, None))

    def test_a_message_that_comes_twice(self):
        self.assertIsNotNone(pick.take(self.conn, self.message()))
        self.assertIsNone(pick.take(self.conn, self.message()))


if __name__ == "__main__":
    unittest.main()
