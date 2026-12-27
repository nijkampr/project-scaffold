import unittest

from checkout_api.give_ups import offer, store


class GiveUps(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO months VALUES ('2026-01-05', '2026-02-01')")
        self.conn.execute("INSERT INTO turns VALUES ('2026-01-05T00:00:00Z', 'animal-rest', 'the month')")

    def order(self, number, total=1210, ticked="2026-01-07T09:00:00Z"):
        offer.take(self.conn, {"order": number, "shop": "delft", "total_cents": total, "ticked_at": ticked,
                               "at": "2026-01-07T09:05:00Z", "deliver_on": "2026-01-07"})
        return self.conn.execute("SELECT * FROM gifts WHERE order_no = ?", (number,)).fetchone()

    def test_the_gift_takes_the_total_to_a_whole_euro(self):
        self.assertEqual(self.order("TC1")["cents"], 90)

    def test_a_round_total_gives_nothing(self):
        self.assertEqual(self.order("TC1", total=1200)["cents"], 0)

    def test_the_charity_of_the_month(self):
        self.assertEqual(self.order("TC1")["charity"], "animal-rest")

    def test_a_cancelled_order_stays_in_the_store(self):
        self.order("TC1")
        offer.cancel(self.conn, "TC1")
        self.assertEqual(self.conn.execute("SELECT state FROM gifts").fetchone()[0], "cancelled")


if __name__ == "__main__":
    unittest.main()
