import unittest

from checkout_api.damage_refunds import feed, pay, run, store


def message(report="DR-1", pieces=1):
    return {"report": report, "order": "TR100001", "article": "A-1001", "name": "oat-drink-1l", "pieces": pieces,
            "at": "2026-01-20T11:05:00Z"}


class Refunds(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        feed.order(self.conn, "TR100001", [("A-1001", "oat-drink-1l", 3, 179), ("A-1002", "eggs-10", 1, 329)])

    def test_the_pieces_that_were_reported(self):
        feed.take(self.conn, message(pieces=2))
        self.assertEqual(run.run(self.conn, "2026-01-20"), [("DF-1", "DR-1", 358)])

    def test_one_refund_for_a_report(self):
        feed.take(self.conn, message())
        run.run(self.conn, "2026-01-20")
        self.assertEqual(run.run(self.conn, "2026-01-21"), [])

    def test_open_refunds_are_paid_once(self):
        feed.take(self.conn, message())
        run.run(self.conn, "2026-01-20")
        self.assertEqual((pay.run(self.conn, "2026-01-21"), pay.run(self.conn, "2026-01-22")), (1, 0))


if __name__ == "__main__":
    unittest.main()
