import unittest

from settlement_worker.stamp_cash import run, send, store


class StampCashTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def card(self, ident, stamps=50):
        self.conn.execute("INSERT INTO cards VALUES (?, 'AC-1', ?, '2026-01-12')", (ident, stamps))

    def ask(self, number, card):
        self.conn.execute("INSERT INTO requests VALUES (?, ?, 'AC-1', '2026-01-20', 'open')", ("SQ-%d" % number, card))

    def test_a_full_card_is_paid_once(self):
        self.card("SC-1")
        self.ask(1, "SC-1")
        self.ask(2, "SC-1")
        self.assertEqual(run.run(self.conn, "2026-01-21", 550, 50), ["SM-1"])

    def test_a_card_that_is_not_full_is_refused(self):
        self.card("SC-1", stamps=49)
        self.ask(1, "SC-1")
        self.assertEqual(run.run(self.conn, "2026-01-21", 550, 50), [])

    def test_open_payments_are_sent_once(self):
        self.card("SC-1")
        self.ask(1, "SC-1")
        run.run(self.conn, "2026-01-21", 550, 50)
        self.assertEqual(send.send(self.conn, "2026-01-23"), (1, 550))
        self.assertEqual(send.send(self.conn, "2026-01-27"), (0, 0))


if __name__ == "__main__":
    unittest.main()
