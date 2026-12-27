import unittest

from checkout_api.meal_cards import cards, store


class MealCardsTest(unittest.TestCase):
    def test_every_line_of_a_box_is_on_its_card(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        cards.product(conn, "I-1", "rice", "none")
        cards.product(conn, "I-2", "cheese", "milk")
        cards.recipe(conn, "curry", 2, "I-1", 1, "2026-01-01")
        cards.recipe(conn, "curry", 4, "I-2", 1, "2026-01-01")
        cards.run(conn, "2026-01-22")
        self.assertEqual([r["sku"] for r in conn.execute("SELECT sku FROM cards ORDER BY sku")], ["I-1", "I-2"])


if __name__ == "__main__":
    unittest.main()
