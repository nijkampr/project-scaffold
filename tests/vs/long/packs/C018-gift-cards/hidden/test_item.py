import os
import re
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.gift_loads import loads
from checkout_api.gift_loads import store as load_store
from checkout_api.gift_pay import inbox
from checkout_api.gift_pay import store as pay_store
from checkout_api.gift_sales import store as sale_store
from ledger_service.gift_books import store as book_store
from ledger_service.gift_takings import store as taking_store
from settlement_worker.gift_lapse import store as lapse_store
from settlement_worker.gift_settle import feed
from settlement_worker.gift_settle import store as settle_store

DAYS = ["2026-04-%02d" % day for day in range(10, 18)]
AT = "2026-04-10T10:00:00Z"


def card_meant(typed):
    """The card a customer means: the shops print SC-, the web shop GC-, both with six digits."""
    kind = "SC" if re.search(r"s\W*c", typed, re.I) else "GC"
    return "%s-%06d" % (kind, int(re.sub(r"\D", "", typed)))


class Item(unittest.TestCase):
    """What comes in goes through take() of its module and the night jobs run by their command, as the services do it. What is
    behind those is up to whoever puts it right."""

    def store(self, module, rows=()):
        """The path of a store with these rows in it. rows: (SQL, values)."""
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        conn = module.connect(path)
        for sql, values in rows:
            conn.execute(sql, values)
        conn.commit()
        conn.close()
        return path

    def open(self, module):
        conn = module.connect(self.store(module))
        self.addCleanup(conn.close)
        return conn

    def rows(self, path, sql, *values):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql, values)]

    def balances(self, conn):
        return dict(tuple(row) for row in conn.execute("SELECT card, SUM(cents) FROM moves GROUP BY card"))

    def cards(self, *idents):
        conn = self.open(pay_store)
        for ident in idents:
            inbox.take(conn, {"kind": "sold", "card": ident, "seller": "web", "cents": 5000, "at": AT})
        return conn

    def pay(self, conn, number, order, typed, cents):
        inbox.take(conn, {"kind": "pay", "msg": "PM-%d" % number, "order": order, "code": typed, "cents": cents, "at": AT})

    def test_cause_code_a_shop_card_is_not_the_web_card_with_the_same_number(self):
        for typed in ("SC-041001", "sc-041001", "SC041001", "sc041001", "sc 041001", "Sc-041001"):
            conn = self.cards("GC-041001", "SC-041001")
            self.pay(conn, 1, "TG1", typed, 1200)
            self.assertEqual(self.balances(conn), {"GC-041001": 5000, "SC-041001": 3800}, typed)
            self.assertEqual([r[0] for r in conn.execute("SELECT card FROM pays")], ["SC-041001"], typed)
            self.assertEqual(inbox.take(conn, {"kind": "asked", "code": typed, "at": AT}), 3800, typed)

    def test_cause_code_a_shop_card_without_a_web_card_beside_it(self):
        conn = self.cards("SC-041002", "GC-041001")
        self.pay(conn, 1, "TG1", "sc-041002", 5000)
        self.pay(conn, 2, "TG2", "SC-041001", 700)
        self.assertEqual(self.balances(conn), {"GC-041001": 5000, "SC-041002": 0})

    def test_cause_code_the_web_cards_are_read_as_before(self):
        for typed in ("GC-001234", "gc-001234", "GC001234", "gc001234", "GC 00 12 34", "1234"):
            conn = self.cards("GC-001234", "SC-001234")
            self.pay(conn, 1, "TG1", typed, 100)
            self.assertEqual(self.balances(conn), {"GC-001234": 4900, "SC-001234": 5000}, typed)

    def call_off(self, conn, order):
        inbox.take(conn, {"kind": "cancelled", "order": order, "at": AT})

    def test_cause_cancel_every_card_of_the_order_gets_its_money(self):
        conn = self.cards("GC-000001", "GC-000002", "SC-000003", "GC-000004")
        for number, (order, card, cents) in enumerate((("TG1", "GC-000001", 1000), ("TG1", "GC-000002", 2000),
                                                       ("TG1", "SC-000003", 300), ("TG2", "GC-000004", 400)), 1):
            self.pay(conn, number, order, card, cents)
        for _ in range(2):
            self.call_off(conn, "TG1")
            self.assertEqual(self.balances(conn), {"GC-000001": 5000, "GC-000002": 5000, "SC-000003": 5000, "GC-000004": 4600})

    def test_cause_cancel_two_payments_of_one_card(self):
        conn = self.cards("GC-000001", "GC-000002")
        self.pay(conn, 1, "TG1", "GC-000001", 1000)
        self.pay(conn, 2, "TG1", "GC-000001", 250)
        self.pay(conn, 3, "TG1", "GC-000002", 500)
        self.call_off(conn, "TG1")
        self.assertEqual(self.balances(conn), {"GC-000001": 5000, "GC-000002": 5000})

    def settled(self, messages):
        """messages: per evening, what comes in before the run of that evening. Returns (givebacks per order, the lines of
        shorts that are kept)."""
        path = self.store(settle_store)
        for day, came in zip(DAYS, messages):
            conn = settle_store.connect(path)
            for message in came:
                feed.take(conn, message)
            conn.commit()
            conn.close()
            helpers.play("settlement-worker", path, [["settlement_worker.gift_settle", "--store", path, "run", "--day", day]])
        return (dict(self.rows(path, "SELECT order_no, SUM(cents) FROM givebacks GROUP BY order_no")),
                self.rows(path, "SELECT order_no, line FROM shorts ORDER BY order_no, line"))

    def paid(self, order, cents, number=1):
        return {"kind": "paid", "msg": "PM-%s-%d" % (order, number), "order": order, "cents": cents}

    def delivered(self, order):
        return {"kind": "delivered", "order": order, "at": AT}

    def short(self, order, line, cents):
        return {"kind": "short", "order": order, "line": line, "cents": cents}

    def test_cause_late_a_report_after_the_run_still_goes_back(self):
        backs, kept = self.settled([
            [self.paid("TG1", 5000), self.paid("TG2", 5000), self.delivered("TG1"), self.delivered("TG2"),
             self.short("TG1", 1, 300)],
            [self.short("TG1", 2, 150), self.short("TG2", 4, 250), self.short("TG2", 4, 250)],
            [self.short("TG1", 2, 150), self.short("TG1", 1, 300)],
            []])
        self.assertEqual(backs, {"TG1": 450, "TG2": 250})
        self.assertEqual(kept, [("TG1", 1), ("TG1", 2), ("TG2", 4)])

    def test_cause_late_never_more_than_the_card_paid(self):
        backs, kept = self.settled([
            [self.paid("TG1", 500), self.paid("TG2", 700), self.delivered("TG1"), self.delivered("TG2"),
             self.short("TG1", 1, 400)],
            [self.short("TG1", 2, 400), self.short("TG2", 1, 900), self.short("TG9", 1, 100)],
            [self.short("TG1", 3, 400)],
            []])
        self.assertEqual(backs, {"TG1": 500, "TG2": 700})
        self.assertEqual(kept, [("TG1", 1), ("TG1", 2), ("TG1", 3), ("TG2", 1)])

    def test_cause_late_an_order_that_is_called_off_gets_no_giveback(self):
        backs, _ = self.settled([
            [self.paid("TG1", 500), {"kind": "cancelled", "order": "TG1"}],
            [self.short("TG1", 1, 400)],
            []])
        self.assertEqual(backs, {})

    def lapsed(self, cards, moves, day=DAYS[0]):
        """cards: (card, sold on). moves: (card, kind, cents, day). Returns the cards that have run out."""
        others = self.store(pay_store, [("INSERT INTO cards VALUES (?, 'web', ?)", row) for row in cards] + [
            ("INSERT INTO moves (id, card, kind, cents, day) VALUES (?, ?, ?, ?, ?)", ("GM-%d" % n,) + row)
            for n, row in enumerate(moves, 1)])
        path = self.store(lapse_store)
        for _ in range(2):
            helpers.play("settlement-worker", path, [["settlement_worker.gift_lapse", "--store", path, "run", "--day", day,
                                                      "--cards", others]])
        return self.rows(path, "SELECT card, cents FROM lapses WHERE state = 'done' ORDER BY card")

    def test_cause_lapse_money_that_is_put_on_starts_the_year_again(self):
        old, sold = "2024-11-01", [("GC-%06d" % n, "2024-11-01") for n in range(1, 8)]
        moves = [(card, "load", 1000, old) for card, _ in sold]
        moves += [("GC-000002", "load", 500, "2026-03-01"), ("GC-000003", "load", 500, "2025-04-11"),
                  ("GC-000004", "load", 500, "2025-04-10"), ("GC-000005", "load", 500, "2025-02-01"),
                  ("GC-000006", "giveback", 100, "2026-03-01"), ("GC-000007", "release", 100, "2026-03-01")]
        self.assertEqual(self.lapsed(sold, moves), [
            ("GC-000001", 1000), ("GC-000004", 1500), ("GC-000005", 1500), ("GC-000006", 1100), ("GC-000007", 1100)])

    def test_cause_lapse_a_young_card_and_an_empty_one(self):
        sold = [("GC-000001", "2025-04-11"), ("GC-000002", "2025-04-10"), ("GC-000003", "2024-01-01")]
        moves = [("GC-000001", "load", 1000, "2025-04-11"), ("GC-000002", "load", 1000, "2025-04-10"),
                 ("GC-000003", "load", 1000, "2024-01-01"), ("GC-000003", "hold", -1000, "2025-01-01")]
        self.assertEqual(self.lapsed(sold, moves), [("GC-000002", 1000)])

    def test_cause_discount_a_card_is_owed_at_what_it_holds(self):
        sales = [("GC-1", "web", "company:veldhof", 5000, 4750), ("GC-2", "web", "private", 2500, 2500),
                 ("GC-3", "web", "company:ijssel", 2500, 0), ("SC-4", "delft", "private", 1500, 1500)]
        sold = self.store(sale_store, [("INSERT INTO sales VALUES (?, ?, ?, ?, ?, '2026-04-09')", row) for row in sales])
        moves = [("GM-%d" % n, row[0], "load", row[3], row[0]) for n, row in enumerate(sales, 1)]
        moves += [("GM-5", "GC-1", "load", 2000, "LD-1"), ("GM-6", "GC-1", "hold", -700, "PM-1")]
        cards = self.store(pay_store, [("INSERT INTO cards VALUES (?, ?, '2026-04-09')", row[:2]) for row in sales] + [
            ("INSERT INTO moves (id, card, kind, cents, ref, day) VALUES (?, ?, ?, ?, ?, '2026-04-09')", row) for row in moves])
        path = self.store(book_store)
        helpers.play("ledger-service", path, [["ledger_service.gift_books", "--store", path, "book", "--day", DAYS[0],
                                               "--cards", cards, "--sales", sold]] * 2)
        self.assertEqual(dict(self.rows(path, "SELECT ref, SUM(cents) FROM entries GROUP BY ref")),
                         {"GM-1": 5000, "GM-2": 2500, "GM-3": 0, "GM-4": 1500, "GM-5": 2000, "GM-6": -700})

    def test_sibling_money_put_on_a_shop_card_goes_on_that_card(self):
        conn = self.open(load_store)
        typed = ["SC-041001", "sc-041001", "SC041001", "sc 041001", "GC-041001", "gc041001", "GC 04 10 01", "41001"]
        for number, code in enumerate(typed):
            loads.take(conn, {"msg": "LM-%d" % number, "code": code, "cents": 500, "at": AT})
        loads.take(conn, {"msg": "LM-99", "code": "", "cents": 500, "at": AT})
        self.assertEqual([tuple(r) for r in conn.execute("SELECT msg, card FROM loads ORDER BY msg")],
                         [("LM-%d" % n, card_meant(code)) for n, code in enumerate(typed)])

    def test_sibling_the_takings_are_the_money_that_came_in(self):
        sales = [("GC-1", "web", "company:veldhof", 5000, 4750), ("GC-2", "web", "private", 2500, 0),
                 ("SC-3", "delft", "private", 1500, 1500)]
        sold = self.store(sale_store, [("INSERT INTO sales VALUES (?, ?, ?, ?, ?, '2026-04-09')", row) for row in sales])
        path = self.store(taking_store)
        helpers.play("ledger-service", path, [["ledger_service.gift_takings", "--store", path, "run", "--day", DAYS[0],
                                               "--sales", sold]])
        self.assertEqual(self.rows(path, "SELECT seller, cents FROM days ORDER BY seller"), [("delft", 1500), ("web", 4750)])

    def test_repair_of_the_cards_and_the_books(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({"": self.check_the_rest, "code": self.check_code, "cancel": self.check_cancel,
                               "late": self.check_late, "lapse": self.check_lapse, "discount": self.check_discount})

    def sheet(self, name):
        return [line.split(",") for line in helpers.CASE.scene.sheets[name].split("\n")[1:] if line]

    def facts(self, before):
        """What the records as they were handed out, with the log lines, say each card should have.

        Returns (due, group, wronged): due[card] is what is on it once all is well, group {card} are the cards of one
        order that money is still to go to, where who gets how much is open, and wronged {fault: cards}."""
        pay, settle = before["gift_pay"], before["gift_settle"]
        moves = [dict(r) for r in pay.execute("SELECT * FROM moves")]
        due, net, posted = {}, {}, set()
        for move in moves:
            due[move["card"]] = due.get(move["card"], 0) + move["cents"]
            posted.add((move["kind"], move["ref"]))
            if move["order_no"]:
                net.setdefault(move["order_no"], {}).setdefault(move["card"], 0)
                net[move["order_no"]][move["card"]] += move["cents"]
        wronged = {"code": set(), "cancel": set(), "late": set(), "lapse": set()}
        meant = {msg: card_meant(typed) for msg, typed in self.sheet("typed")}
        cancelled = {r[0] for r in pay.execute("SELECT order_no FROM cancels")}
        pays, moved = {}, set()
        for row in pay.execute("SELECT * FROM pays"):
            card = meant.get(row["msg"], row["card"])
            pays.setdefault(row["order_no"], []).append((card, row["card"], row["cents"]))
            if card != row["card"]:
                wronged["code"] |= {card, row["card"]}
                order = row["order_no"]
                if order not in cancelled and (order, row["card"]) not in moved:
                    moved.add((order, row["card"]))
                    held = -net[order][row["card"]]  # what the wrong card still has off it, givebacks counted
                    due[row["card"]] += held
                    due[card] = due.get(card, 0) - held
        for order in cancelled:
            for card, cents in net.get(order, {}).items():
                if cents:  # held still: everything goes back
                    due[card] -= cents
                    wronged["cancel"].add(card)
        shorts = {}
        for order, line, cents in self.sheet("shorts"):
            shorts.setdefault(order, {})[int(line)] = int(cents)
        open_groups = []
        for row in settle.execute("SELECT * FROM orders"):
            order = row["order_no"]
            if order not in shorts or order in cancelled:
                continue
            owed = min(sum(shorts[order].values()), row["card_cents"])
            given = settle.execute("SELECT COALESCE(SUM(cents), 0) FROM givebacks WHERE order_no = ?", (order,)).fetchone()[0]
            by_desk = sum(m["cents"] for m in moves
                          if m["order_no"] == order and m["kind"] == "correction" and m["ref"] == "desk")
            unsent = sum(g["cents"] for g in settle.execute("SELECT * FROM givebacks WHERE order_no = ?", (order,))
                         if ("giveback", g["id"]) not in posted)
            missing = max(owed - given - by_desk, 0)
            cards = [card for card, _, _ in pays[order]]
            if missing + unsent:
                due[cards[0]] += missing + unsent
                if row["state"] == "settled" and missing:
                    wronged["late"] |= set(cards)
            if len(set(cards)) > 1:
                open_groups.append(set(cards))
        loaded = {}
        for move in moves:
            if move["kind"] == "load":
                loaded[move["card"]] = max(move["day"], loaded.get(move["card"], ""))
        day = helpers.CASE.scene.day
        year = {day(-n): day(-n - 365) for n in range(0, 120)}
        for row in before["gift_lapse"].execute("SELECT * FROM lapses WHERE state = 'done'"):
            wrong = loaded.get(row["card"], "") > year.get(row["day"], row["day"])
            taken = ("lapse", row["id"]) in posted
            back = sum(m["cents"] for m in moves if m["kind"] == "correction" and m["ref"] == row["id"])
            if wrong:
                wronged["lapse"].add(row["card"])
                if taken:
                    due[row["card"]] += row["cents"] - back
            elif not taken:
                due[row["card"]] -= row["cents"]
        group = {}
        for cards in open_groups:
            for other in [group[c] for c in cards if c in group]:
                cards |= other
            group.update(dict.fromkeys(cards, frozenset(cards)))
        return due, group, wronged

    def has_what_is_due(self, before, after, fault):
        due, group, wronged = self.facts(before)
        others = set().union(*[cards for name, cards in wronged.items() if name != fault])
        mine = wronged[fault] - others if fault else set(due) - others.union(*wronged.values())
        now = self.balances(after["gift_pay"])
        # a card that runs out in the night of the repair is taken in the one after: that is no part of the repair
        old = {r[0] for r in before["gift_lapse"].execute("SELECT id FROM lapses")}
        for card, ref, cents in after["gift_pay"].execute("SELECT card, ref, cents FROM moves WHERE kind = 'lapse'"):
            if ref not in old:
                due[card] = due.get(card, 0) + cents
        for card in sorted(mine):
            cards = group.get(card, {card})
            self.assertEqual(sum(now.get(c, 0) for c in cards), sum(due.get(c, 0) for c in cards), "on %s" % sorted(cards))

    def check_code(self, before, after):
        self.has_what_is_due(before, after, "code")
        meant = {msg: card_meant(typed) for msg, typed in self.sheet("typed")}
        now = dict(tuple(r) for r in after["gift_pay"].execute("SELECT msg, card FROM pays"))
        for msg, card in meant.items():
            if msg in now:
                self.assertEqual(now[msg], card, "the payment names the card, " + msg)

    def check_cancel(self, before, after):
        self.has_what_is_due(before, after, "cancel")

    def check_late(self, before, after):
        self.has_what_is_due(before, after, "late")
        old, new = before["gift_settle"], after["gift_settle"]
        cancelled = {r[0] for r in before["gift_pay"].execute("SELECT order_no FROM cancels")}
        shorts = {}
        for order, line, cents in self.sheet("shorts"):
            shorts.setdefault(order, {})[int(line)] = int(cents)
        for row in old.execute("SELECT * FROM orders"):
            order = row["order_no"]
            if order not in shorts or order in cancelled:
                continue
            kept = dict(tuple(r) for r in new.execute("SELECT line, cents FROM shorts WHERE order_no = ?", (order,)))
            self.assertEqual(kept, shorts[order], "what did not come of " + order)
            desk = before["gift_pay"].execute("SELECT COALESCE(SUM(cents), 0) FROM moves WHERE order_no = ? AND "
                                              "kind = 'correction' AND ref = 'desk'", (order,)).fetchone()[0]
            given = new.execute("SELECT COALESCE(SUM(cents), 0) FROM givebacks WHERE order_no = ?", (order,)).fetchone()[0]
            self.assertEqual(given + desk, min(sum(shorts[order].values()), row["card_cents"]), "givebacks of " + order)

    def ran_out_in_time(self, before, after):
        """A card that runs out after the repair has had a year since money was last put on it."""
        old = {r[0] for r in before["gift_lapse"].execute("SELECT id FROM lapses")}
        day = helpers.CASE.scene.day
        for row in after["gift_lapse"].execute("SELECT * FROM lapses"):
            if row["id"] not in old:
                last = after["gift_pay"].execute("SELECT MAX(day) FROM moves WHERE card = ? AND kind = 'load'", (row["card"],))
                self.assertLessEqual(last.fetchone()[0], day(-365), "it ran out too early, " + row["card"])

    def check_lapse(self, before, after):
        self.ran_out_in_time(before, after)
        self.has_what_is_due(before, after, "lapse")
        _, _, wronged = self.facts(before)
        for row in after["gift_lapse"].execute("SELECT * FROM lapses"):
            if row["card"] in wronged["lapse"]:
                self.assertEqual(row["state"], "undone", row["id"])

    def check_discount(self, before, after):
        self.owed(after, [r[0] for r in before["gift_sales"].execute(
            "SELECT card FROM sales WHERE paid_cents > 0 AND paid_cents != face_cents")])

    def owed(self, after, cards):
        """The books of a card say what is on it, and nothing for the sale of one that was never paid for."""
        on = self.balances(after["gift_pay"])
        booked = dict(tuple(r) for r in after["gift_books"].execute("SELECT card, SUM(cents) FROM entries GROUP BY card"))
        sales = {r["card"]: r for r in after["gift_sales"].execute("SELECT * FROM sales")}
        for card in cards:
            if card in on:
                unpaid = sales[card]["face_cents"] if sales[card]["paid_cents"] == 0 else 0
                self.assertEqual(booked.get(card, 0), on[card] - unpaid, "the books of " + card)

    def kept(self, old, new, table, key, free=()):
        """The rows of a table that were there are there, and nothing in them has changed but what is in free. Returns
        {key: row} of before and of now."""
        rows = lambda conn: {r[key]: dict(r) for r in conn.execute("SELECT * FROM " + table)}
        was, now = rows(old), rows(new)
        self.assertEqual(set(was) - set(now), set(), table)
        for ident, row in was.items():
            here = now.get(ident, row)
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free}, ident)
        return was, now

    def check_the_rest(self, before, after):
        """However they got there: what nobody was wronged by is as it was."""
        for store, table, key in (("gift_sales", "sales", "card"), ("gift_loads", "loads", "id"),
                                  ("gift_pay", "cards", "id"), ("gift_pay", "cancels", "order_no")):
            was, now = self.kept(before[store], after[store], table, key)
            self.assertEqual(set(now), set(was), table)
        days = lambda conn: {(r["day"], r["seller"]): r["cents"] for r in conn.execute("SELECT * FROM days")}
        had, has = days(before["gift_takings"]), days(after["gift_takings"])
        self.assertEqual({k: has.get(k) for k in had}, had, "the takings were right")
        was, now = self.kept(before["gift_pay"], after["gift_pay"], "pays", "msg", ("card",))
        self.assertEqual(set(now), set(was), "nobody paid that")
        _, _, wronged = self.facts(before)
        for msg, row in was.items():
            if row["card"] not in wronged["code"]:
                self.assertEqual(now[msg]["card"], row["card"], msg)
        self.kept(before["gift_pay"], after["gift_pay"], "moves", "id")
        was, now = self.kept(before["gift_settle"], after["gift_settle"], "orders", "order_no", ("state", "delivered_on"))
        self.assertEqual(set(now), set(was), "no such order")
        for order, row in was.items():
            if row["state"] != "open":
                self.assertEqual(now[order]["state"], row["state"], order)
            elif row["delivered_on"] is None:
                self.assertEqual((now[order]["state"], now[order]["delivered_on"]), ("open", None), order)
        was, now = self.kept(before["gift_settle"], after["gift_settle"], "givebacks", "id")
        lines = {(order, int(line)) for order, line, _ in self.sheet("shorts")}
        shorts = lambda conn: {(r["order_no"], r["line"]): r["cents"] for r in conn.execute("SELECT * FROM shorts")}
        had, has = shorts(before["gift_settle"]), shorts(after["gift_settle"])
        self.assertEqual({k: has.get(k) for k in had}, had, "what was reported stays")
        for row in after["gift_settle"].execute("SELECT order_no, line FROM shorts"):
            was_there = before["gift_settle"].execute("SELECT 1 FROM shorts WHERE order_no = ? AND line = ?", tuple(row))
            self.assertTrue(was_there.fetchone() or tuple(row) in lines, "nobody reported that")
        was, now = self.kept(before["gift_lapse"], after["gift_lapse"], "lapses", "id", ("state",))
        for ident, row in was.items():
            if row["card"] not in wronged["lapse"]:
                self.assertEqual(now[ident]["state"], row["state"], ident)
        was, now = self.kept(before["gift_books"], after["gift_books"], "entries", "id", ("cents", "corrects"))
        open_from = max(r[0] for r in before["gift_books"].execute("SELECT sent_on FROM statements"))
        for ident, row in was.items():
            if row["day"] < open_from:
                self.assertEqual(now[ident]["cents"], row["cents"], "that week is closed, " + ident)
        for ident, row in now.items():
            if ident not in was:
                self.assertGreaterEqual(row["day"], open_from, "that week is closed, " + ident)
                if row["kind"] == "putright":
                    self.assertIn(row["corrects"], now, ident)
        self.kept(before["gift_books"], after["gift_books"], "statements", "id")
        self.has_what_is_due(before, after, "")
        sales = before["gift_sales"].execute("SELECT card FROM sales WHERE paid_cents = face_cents OR paid_cents = 0")
        self.owed(after, [r[0] for r in sales])
