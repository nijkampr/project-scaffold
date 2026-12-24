import unittest

import helpers
from checkout_api.gift_cards import inbox
from checkout_api.gift_cards import store as gift_store
from checkout_api.loyalty_points import inbox as points
from checkout_api.loyalty_points import store as points_store

AT = "2026-04-14T10:00:00Z"


def spend(event, ident, cents=1250, order="ord_1"):
    return {"event": event, "kind": "spend", "card": "GC-1", "cents": cents, "at": AT, "spend": ident, "order": order,
            "till": "T-1"}


def load(event, cents):
    return {"event": event, "kind": "load", "card": "GC-1", "cents": cents, "at": AT}


def balance(*messages):
    conn = gift_store.connect(":memory:")
    conn.execute("INSERT INTO cards (id, balance_cents, opened_on) VALUES ('GC-1', 0, '2026-04-01')")
    for message in messages:
        inbox.take(conn, message)
    kept = conn.execute("SELECT balance_cents FROM cards").fetchone()[0]
    return kept, conn.execute("SELECT SUM(cents) FROM moves").fetchone()[0]


class Item(unittest.TestCase):
    def test_cause_a_spend_that_is_sent_again(self):
        self.assertEqual(balance(load("ev-1", 9000), spend("ev-2", "gs-1"), spend("ev-3", "gs-1"),
                                 spend("ev-4", "gs-1")),
                         (7750, 7750))

    def test_cause_two_spends_of_one_order_both_count(self):
        self.assertEqual(balance(load("ev-1", 9000), spend("ev-2", "gs-1"), spend("ev-3", "gs-2")), (6500, 6500))

    def test_cause_the_same_message_twice_still_counts_once(self):
        self.assertEqual(balance(load("ev-1", 9000), load("ev-1", 9000), load("ev-5", 9000), spend("ev-2", "gs-1"),
                                 spend("ev-2", "gs-1")), (16750, 16750))

    def test_sibling_points_for_each_step_once(self):
        conn = points_store.connect(":memory:")
        for step, number in (("paid", 30), ("paid", 30), ("delivered", 10), ("delivered", 10)):
            points.take(conn, {"event": "ord_1:" + step, "order": "ord_1", "member": "M-1", "points": number, "at": AT})
        points.take(conn, {"event": "ord_2:paid", "order": "ord_2", "member": "M-1", "points": 30, "at": AT})
        self.assertEqual(points.total(conn, "M-1"), 70)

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
        for ident, was in moves.items():
            self.assertIn(ident, now, "a move is gone")
            self.assertEqual({k: now[ident][k] for k in was}, was)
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
            self.assertEqual(after_cards[ident]["balance_cents"], was["balance_cents"] + owed.get(ident, 0), ident)
        self.assertEqual([tuple(r) for r in before["loyalty_points"].execute("SELECT id, member, points, event FROM points")],
                         [tuple(r) for r in after["loyalty_points"].execute("SELECT id, member, points, event FROM points")])
