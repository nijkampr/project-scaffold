import unittest

import helpers
from checkout_api.gift_cards import inbox
from checkout_api.gift_cards import store as gift_store
from checkout_api.loyalty_points import inbox as points
from checkout_api.loyalty_points import store as points_store

AT = "2026-04-14T10:00:00Z"


def spend(event, ident, card="GC-1", till="T-1", order="ord_1"):
    return {"event": event, "kind": "spend", "card": card, "cents": 1250, "at": AT, "spend": ident, "order": order,
            "till": till}


def load(event, cents, card="GC-1"):
    return {"event": event, "kind": "load", "card": card, "cents": cents, "at": AT}


def balance(*messages):
    """[(balance, sum of the moves)] of two cards."""
    conn = gift_store.connect(":memory:")
    for card in ("GC-1", "GC-2"):
        conn.execute("INSERT INTO cards (id, balance_cents, opened_on) VALUES (?, 0, '2026-04-01')", (card,))
    for message in messages:
        inbox.take(conn, message)
    found = [tuple(row) for row in conn.execute(
        "SELECT balance_cents, (SELECT COALESCE(SUM(cents), 0) FROM moves WHERE card = cards.id) FROM cards ORDER BY id")]
    conn.close()
    return found


class Item(unittest.TestCase):
    def test_cause_a_spend_that_is_sent_again(self):
        self.assertEqual(balance(load("ev-1", 9000), load("ev-2", 5000, "GC-2"), spend("ev-3", "gs-1"), spend("ev-4", "gs-1"),
                                 spend("ev-5", "gs-2", "GC-2", "T-2", "ord_2"), spend("ev-6", "gs-1"),
                                 spend("ev-7", "gs-2", "GC-2", "T-2", "ord_2")),
                         [(7750, 7750), (3750, 3750)])

    def test_cause_two_spends_of_one_order_both_count(self):
        """From one card, from two, and at two tills: all that is the same about them is the order and the amount."""
        self.assertEqual(balance(load("ev-1", 9000), load("ev-2", 5000, "GC-2"), spend("ev-3", "gs-1"), spend("ev-4", "gs-2"),
                                 spend("ev-5", "gs-3", "GC-2"), spend("ev-6", "gs-4", "GC-2", "T-2")),
                         [(6500, 6500), (2500, 2500)])

    def test_cause_the_same_message_twice_still_counts_once(self):
        self.assertEqual(balance(load("ev-1", 9000), load("ev-1", 9000), load("ev-5", 9000), spend("ev-2", "gs-1"),
                                 spend("ev-2", "gs-1")), [(16750, 16750), (0, 0)])

    def test_sibling_points_for_each_step_once(self):
        conn = points_store.connect(":memory:")
        for step, number in (("paid", 30), ("paid", 30), ("delivered", 10), ("delivered", 10)):
            points.take(conn, {"event": "ord_1:" + step, "order": "ord_1", "member": "M-1", "points": number, "at": AT})
        points.take(conn, {"event": "ord_2:paid", "order": "ord_2", "member": "M-1", "points": 30, "at": AT})
        points.take(conn, {"event": "ord_3:paid", "order": "ord_3", "member": "M-2", "points": 30, "at": AT})
        self.assertEqual((points.total(conn, "M-1"), points.total(conn, "M-2")), (70, 30))

    def test_repair_of_the_cards(self):
        helpers.CASE.repaired(self.check)

    def check(self, before, after):
        old, new = before["gift_cards"], after["gift_cards"]
        rows = lambda conn, table: {row["id"]: dict(row) for row in conn.execute("SELECT * FROM " + table)}
        moves, now = rows(old, "moves"), rows(new, "moves")
        owed, seen = {}, set()
        for move in sorted(moves.values(), key=lambda m: (m["at"], int(m["id"][3:]))):
            if move["kind"] == "spend" and move["spend"] in seen:
                owed[move["card"]] = owed.get(move["card"], 0) - move["cents"]
            seen.add(move["spend"])
            if move["remark"] == "HB-2421":
                owed[move["card"]] = owed.get(move["card"], 0) - move["cents"]
        self.assertEqual(set(moves) - set(now), set(), "a move is gone")
        for ident, was in moves.items():
            self.assertEqual({k: now.get(ident, was)[k] for k in was}, was)
        given = {}
        for ident, move in now.items():
            if ident not in moves:
                self.assertEqual(move["kind"], "correction")
                given[move["card"]] = given.get(move["card"], 0) + move["cents"]
        self.assertEqual({c: cents for c, cents in given.items() if cents},
                         {c: cents for c, cents in owed.items() if cents})
        cards, after_cards = rows(old, "cards"), rows(new, "cards")
        self.assertEqual(sorted(cards), sorted(after_cards))
        for ident, was in cards.items():
            self.assertEqual(after_cards.get(ident, was)["balance_cents"], was["balance_cents"] + owed.get(ident, 0), ident)
