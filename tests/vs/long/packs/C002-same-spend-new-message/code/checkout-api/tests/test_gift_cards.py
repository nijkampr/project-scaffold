import unittest

from checkout_api.gift_cards import cards, inbox, store

AT = "2026-01-20T10:00:00Z"


def load(event, cents, card="GC-1"):
    return {"event": event, "kind": "load", "card": card, "cents": cents, "at": AT}


def spend(event, cents, ident, order="ord_1", card="GC-1"):
    return {"event": event, "kind": "spend", "card": card, "cents": cents, "at": AT, "spend": ident, "order": order,
            "till": "T-01"}


class GiftCardsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO cards VALUES ('GC-1', 0, '2026-01-20')")

    def take(self, *messages):
        return [inbox.take(self.conn, message) for message in messages]

    def test_a_card_is_loaded_and_spent(self):
        self.assertEqual(self.take(load("ev-1", 5000), spend("ev-2", 1250, "gs-1")), ["taken", "taken"])
        self.assertEqual(cards.balance(self.conn, "GC-1"), 3750)

    def test_two_spends_for_one_order(self):
        self.take(load("ev-1", 5000), spend("ev-2", 1250, "gs-1"), spend("ev-3", 1250, "gs-2"))
        self.assertEqual(cards.balance(self.conn, "GC-1"), 2500)

    def test_more_than_there_is_is_refused(self):
        self.assertEqual(self.take(load("ev-1", 1000), spend("ev-2", 1250, "gs-1")), ["taken", "refused"])

    def test_the_same_message_twice(self):
        self.take(load("ev-1", 5000), spend("ev-2", 1250, "gs-1"), spend("ev-2", 1250, "gs-1"))
        self.assertEqual(cards.balance(self.conn, "GC-1"), 3750)


if __name__ == "__main__":
    unittest.main()
