import unittest

from settlement_worker.match_reprice import run, store


class MatchReprice(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO shelf VALUES ('GA-1', 200)")

    def offer(self, number, cents, rival="dirkzwager"):
        self.conn.execute("INSERT INTO offers VALUES (?, ?, '2026-01-20', 'GA-1', ?, NULL)", (number, rival, cents))

    def test_the_cheaper_price_of_yesterday(self):
        self.offer(1, 180)
        self.assertEqual(run.run(self.conn, "2026-01-21", ["dirkzwager"]), 1)

    def test_a_rival_we_do_not_follow(self):
        self.offer(1, 180, "veemarkt")
        self.assertEqual(run.run(self.conn, "2026-01-21", ["dirkzwager"]), 0)
