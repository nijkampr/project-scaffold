import unittest

from settlement_worker.match_paybacks import run, store


class MatchPaybacks(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def order(self, number, day="2026-01-20", paid=200):
        self.conn.execute("INSERT INTO orders VALUES (?, 'assen', ?)", (number, day))
        self.conn.execute("INSERT INTO lines VALUES (?, 'GA-1', 2, ?)", (number, paid))
        self.conn.execute("INSERT INTO handed VALUES (?, ?, 'GA-1', 2, ?)", ("HM-" + number, number, day))

    def offer(self, number, cents, day="2026-01-20", rival="dirkzwager", off=None):
        self.conn.execute("INSERT INTO offers VALUES (?, ?, ?, 'GA-1', ?, ?)", (number, rival, day, cents, off))

    def paid(self):
        return [tuple(r) for r in self.conn.execute("SELECT order_no, cents, state FROM paybacks ORDER BY id")]

    def test_the_difference_for_each_one(self):
        self.order("TM1")
        self.offer(1, 170)
        run.run(self.conn, "2026-01-21", "dirkzwager")
        self.assertEqual(self.paid(), [("TM1", 60, "open")])

    def test_nothing_when_we_were_not_dearer(self):
        self.order("TM1")
        self.offer(1, 200)
        self.assertEqual(run.run(self.conn, "2026-01-21", "dirkzwager"), [])

    def test_an_offer_that_is_off(self):
        self.order("TM1")
        self.offer(1, 170, off="phone")
        self.assertEqual(run.run(self.conn, "2026-01-21", "dirkzwager"), [])

    def test_only_once(self):
        self.order("TM1")
        self.offer(1, 170)
        run.run(self.conn, "2026-01-21", "dirkzwager")
        self.assertEqual(run.run(self.conn, "2026-01-22", "dirkzwager"), [])
