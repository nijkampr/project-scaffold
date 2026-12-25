import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.recall_holds import store as hold_store
from checkout_api.recall_intake import store as intake_store
from checkout_api.recall_notices import store as notice_store
from ledger_service.recall_doorstep import store as door_store
from ledger_service.recall_writeoffs import store as book_store
from settlement_worker.recall_claims import store as claim_store
from settlement_worker.recall_refunds import store as refund_store

DAY = "2026-01-%02d"


def at(day, clock="10:00"):
    return DAY % day + "T%s:00Z" % clock


def row(table, columns, *values):
    return "INSERT INTO %s (%s) VALUES (%s)" % (table, columns, ", ".join("?" * len(values))), values


class Item(unittest.TestCase):
    """The night jobs run as the night runs them, by their command. What a function in them is called or takes is up to whoever
    puts it right."""

    def store(self, module, came=()):
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        conn = module.connect(path)
        for sql, values in came:
            conn.execute(sql, values)
        conn.commit()
        conn.close()
        return path

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(one) for one in conn.execute(sql)]

    def night(self, repo, module, path, nights, extra=(), command="run", settings=None):
        """nights: [(day of the run, [what came in before it]), ...]."""
        steps = []
        for day, came in nights:
            steps += [came, ["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command, "--day", DAY % day, *extra]]
        helpers.play(repo, path, steps, settings)

    # -- who gets a warning -------------------------------------------------------------------------

    def warnings(self):
        holds = self.store(hold_store, [row("holds", "hall, article, lot, supplier, number, on_at, since", *one) for one in (
            ("in-1", "A-101", "L1", "veenstra", "Q-1", at(10, "05:00"), at(15, "00:20")),
            ("in-2", "A-130", "L2", "zuivelhof", "Q-1", at(12, "05:00"), at(16, "00:20")),
            ("in-1", "A-117", "L3", "veenstra", "Q-2", at(10, "05:00"), at(15, "00:20")),
            ("in-1", "A-155", "L4", "zuivelhof", "Q-1", at(10, "05:00"), at(15, "00:20")))])
        came = []

        def order(number, hall, placed, lines, picks, state="taken"):
            came.append(row("orders", "order_no, customer, hall, placed_at, deliver_on, state", number, "CU-1", hall, placed,
                            placed[:10], state))
            came.extend(row("lines", "order_no, article, packs", number, article, 2) for article in lines)
            came.extend(row("picks", "order_no, article, packs, picked_at", number, article, 1, when) for article, when in picks)

        one = ["A-101"]
        order("ahead", "in-1", at(8), one, [("A-101", at(12))])
        order("after", "in-1", at(12), one, [("A-101", at(16))])
        order("first-moment", "in-1", at(1), one, [("A-101", at(10, "05:00"))])
        order("last-moment", "in-1", at(12), one, [("A-101", at(15, "00:20"))])
        order("before", "in-1", at(9), one, [("A-101", at(9, "12:00"))])
        order("called-off", "in-1", at(12), one, [], "cancelled")
        order("not-picked", "in-1", at(14), one, [])
        order("two-goes", "in-1", at(11), one, [("A-101", at(11, "11:00")), ("A-101", at(11, "13:00"))])
        order("second-go", "in-1", at(9), one, [("A-101", at(9, "12:00")), ("A-101", at(10, "12:00"))])
        order("other-hall", "in-2", at(11), one, [("A-101", at(11, "12:00"))])
        order("not-in-the-box", "in-1", at(11), ["A-101", "A-190"], [("A-190", at(11, "12:00"))])
        order("two-recalls", "in-1", at(8), ["A-101", "A-117"], [("A-101", at(11)), ("A-117", at(11))])
        order("two-suppliers", "in-1", at(8), ["A-101", "A-155"], [("A-101", at(11)), ("A-155", at(11))])
        order("tilburg", "in-2", at(9), ["A-130"], [("A-130", at(13))])
        path = self.store(notice_store)
        self.night("checkout-api", "recall_notices", path, [(20, came), (21, [])], ["--holds", holds],
                   settings={"recall_notices:order_ahead_days": 6})
        return self.rows(path, "SELECT order_no, supplier, number FROM notices WHERE kind = 'recall' AND state != 'withdrawn' "
                               "ORDER BY 1, 2, 3")

    def test_cause_ahead_the_day_the_box_was_packed(self):
        soup = ("veenstra", "Q-1")
        self.assertEqual(self.warnings(), sorted([
            ("ahead",) + soup, ("first-moment",) + soup, ("two-goes",) + soup, ("second-go",) + soup,
            ("two-recalls",) + soup, ("two-recalls", "veenstra", "Q-2"), ("two-suppliers",) + soup,
            ("two-suppliers", "zuivelhof", "Q-1"), ("tilburg", "zuivelhof", "Q-1")]))

    # -- where a lot has been -----------------------------------------------------------------------

    def test_cause_moved_a_lot_is_held_where_the_lorry_took_it(self):
        intake = self.store(intake_store)
        path = self.store(hold_store)

        def recall(number, article, lot):
            conn = sqlite3.connect(intake)
            conn.execute(*row("lots", "supplier, number, article, lot, at", "veenstra", number, article, lot, at(1)))
            conn.commit()
            conn.close()

        def lorry(ident, way, article, lot, when, kind="sent"):
            here, there = ("in-1", "in-2") if way == 1 else ("in-2", "in-1")
            return row("moves", "transfer, kind, from_hall, to_hall, article, lot, packs, at", ident, kind, here, there,
                       article, lot, 24, when)

        def delivery(ident, hall, article, lot):
            return row("deliveries", "id, hall, article, lot, packs, at", ident, hall, article, lot, 96, at(10, "05:00"))

        def night(day, came):
            self.night("checkout-api", "recall_holds", path, [(day, came)], ["--intake", intake],
                       settings={"recall_holds:halls_pass_stock": True})

        recall("Q-1", "A-101", "L1")
        recall("Q-2", "A-155", "L5")
        recall("Q-3", "A-117", "L6")
        night(19, [delivery("DL-1", "in-1", "A-101", "L1"), delivery("DL-2", "in-2", "A-155", "L5"),
                   delivery("DL-3", "in-2", "A-117", "L6"), delivery("DL-4", "in-1", "A-163", "L7")])
        night(20, [
            lorry("MV-1", 1, "A-101", "L1", at(19, "09:00")),
            lorry("MV-2", 1, "A-101", "L9", at(19, "08:00")),  # the same article, another lot
            lorry("MV-3", 1, "A-184", "L1", at(19, "08:10")),  # the same lot name, another article
            lorry("MV-4", 2, "A-155", "L5", at(19, "09:30")), lorry("MV-4", 2, "A-155", "L5", at(19, "11:30"), "back"),
            lorry("MV-5", 2, "A-117", "L6", at(19, "09:40")),
            lorry("MV-6", 1, "A-163", "L7", at(19, "09:50")),  # called back only later
            lorry("MV-7", 1, "A-178", "L8", at(19, "09:55"))])  # turned away, then called back
        night(21, [lorry("MV-7", 1, "A-178", "L8", at(20, "07:00"), "back")])
        recall("Q-4", "A-163", "L7")
        recall("Q-5", "A-178", "L8")
        night(22, [delivery("DL-5", "in-1", "A-178", "L8")])
        self.assertEqual(self.rows(path, "SELECT hall, article, lot, on_at FROM holds ORDER BY 1, 2, 3"), [
            ("in-1", "A-101", "L1", at(10, "05:00")), ("in-1", "A-117", "L6", at(19, "09:40")),
            ("in-1", "A-163", "L7", at(10, "05:00")), ("in-1", "A-178", "L8", at(10, "05:00")),
            ("in-2", "A-101", "L1", at(19, "09:00")), ("in-2", "A-117", "L6", at(10, "05:00")),
            ("in-2", "A-155", "L5", at(10, "05:00")), ("in-2", "A-163", "L7", at(19, "09:50"))])

    # -- a supplier who finds more ------------------------------------------------------------------

    def test_cause_amend_a_follow_up_brings_its_lots(self):
        def message(supplier, number, revision, article, lots, day):
            return row("inbox", "supplier, number, revision, article, lots, at", supplier, number, revision, article, lots,
                       at(day))

        first = message("veenstra", "Q-1", 1, "A-101", "L1,L2", 18)
        other = message("zuivelhof", "Q-1", 1, "A-130", "L3", 18)
        later = message("zuivelhof", "Q-1", 2, "A-130", "L3,L1", 19)
        path = self.store(intake_store)
        self.night("checkout-api", "recall_intake", path, [
            (19, [first, first, other]),
            (20, [message("veenstra", "Q-1", 2, "A-101", "L1,L2,L4", 19), later, later, first,
                  message("akkerman", "Q-9", 1, "A-178", "L6", 19), message("akkerman", "Q-9", 2, "A-178", "L6,L7", 19)])],
            settings={"recall_intake:follow_ups": True})
        self.assertEqual(self.rows(path, "SELECT supplier, number, article, lot FROM lots ORDER BY 1, 2, 3, 4"), [
            ("akkerman", "Q-9", "A-178", "L6"), ("akkerman", "Q-9", "A-178", "L7"), ("veenstra", "Q-1", "A-101", "L1"),
            ("veenstra", "Q-1", "A-101", "L2"), ("veenstra", "Q-1", "A-101", "L4"), ("zuivelhof", "Q-1", "A-130", "L1"),
            ("zuivelhof", "Q-1", "A-130", "L3")])
        self.assertEqual(sorted(set(self.rows(path, "SELECT supplier, number FROM recalls"))), [
            ("akkerman", "Q-9"), ("veenstra", "Q-1"), ("zuivelhof", "Q-1")])

    # -- what goes back to the customer -------------------------------------------------------------

    def test_cause_part_what_was_paid_back_at_the_door(self):
        warned, came = [], []

        def money(order, kind, cents, article="A-101"):
            came.append(row("money", "order_no, article, kind, cents, at", order, article, kind, cents, at(12)))

        def warn(order, supplier="veenstra", number="Q-1", article="A-101"):
            warned.append(row("notices", "id, order_no, supplier, number, article, kind, state, made_on",
                              "RN-%d" % (len(warned) + 1), order, supplier, number, article, "recall", "open", DAY % 15))

        for order, moved in (("part", [("receipt", 498), ("door", -249)]), ("all", [("receipt", 498), ("door", -498)]),
                             ("present", [("receipt", 398), ("goodwill", -150)]),
                             ("both", [("receipt", 498), ("door", -249), ("goodwill", -100)]),
                             ("offer", [("receipt", 398), ("door", -199)]),
                             ("twice", [("receipt", 498), ("door", -166), ("door", -166)]),
                             ("till", [("receipt", 498)]), ("till-other", [("receipt", 498)]), ("plain", [("receipt", 249)])):
            warn(order)
            for kind, cents in moved:
                money(order, kind, cents)
        warn("two")
        warn("two", "oldenbeek", "Q-2", "A-117")
        money("two", "receipt", 498)
        money("two", "receipt", 658, "A-117")
        money("two", "door", -329, "A-117")
        for order, number in (("till", "Q-1"), ("till-other", "Q-7")):
            came.append(row("by_hand", "order_no, supplier, number, cents, who, day", order, "veenstra", number, 498, "S",
                            DAY % 14))
        notices = self.store(notice_store, warned)
        path = self.store(refund_store)
        self.night("settlement-worker", "recall_refunds", path, [(20, came), (21, [])], ["--notices", notices],
                   settings={"recall_refunds:money_at_the_door": True})
        self.assertEqual(self.rows(path, "SELECT order_no, number, SUM(cents) FROM refunds WHERE state != 'withdrawn' "
                                         "GROUP BY 1, 2 ORDER BY 1, 2"), [
            ("both", "Q-1", 249), ("offer", "Q-1", 199), ("part", "Q-1", 249), ("plain", "Q-1", 249),
            ("present", "Q-1", 398), ("till-other", "Q-1", 498), ("twice", "Q-1", 166), ("two", "Q-1", 498),
            ("two", "Q-2", 329)])

    # -- what the halls take off --------------------------------------------------------------------

    COUNTS = (("CT-1", "in-2", "A-101", 3, "case"), ("CT-2", "in-1", "A-101", 30, "pack"), ("CT-3", "in-2", "A-163", 2, "case"),
              ("CT-4", "in-2", "A-117", 5, "pack"), ("CT-5", "in-1", "A-117", 2, "case"))
    ARTICLES = (("A-101", "soup", 141, 8), ("A-117", "butter", 188, 12), ("A-163", "spinach", 92, 16))

    def stocked(self):
        came = [row("articles", "article, name, cost_cents, per_case", *one) for one in self.ARTICLES]
        return came + [row("counts", "id, supplier, number, hall, article, lot, qty, unit, at", ident, "veenstra", "Q-1", hall,
                           article, "L1", qty, unit, at(15)) for ident, hall, article, qty, unit in self.COUNTS]

    def test_cause_cases_a_case_is_its_packs(self):
        path = self.store(book_store)
        self.night("ledger-service", "recall_writeoffs", path, [(20, self.stocked()), (21, [])],
                   settings={"recall_writeoffs:own_counts_in_the_south": True})
        self.assertEqual(self.rows(path, "SELECT count_id, SUM(packs), SUM(cents) FROM entries GROUP BY 1 ORDER BY 1"), [
            ("CT-1", 24, 3384), ("CT-2", 30, 4230), ("CT-3", 32, 2944), ("CT-4", 5, 940), ("CT-5", 24, 4512)])

    def test_sibling_the_claim_counts_as_the_write_offs_do(self):
        came = [row("articles", "article, name, cost_cents, per_case", *one) for one in self.ARTICLES]
        came += [row("recalls", "supplier, number, article, counted", supplier, "Q-1", article, 1)
                 for supplier, article in (("veenstra", "A-101"), ("akkerman", "A-163"))]
        came += [row("counts", "id, supplier, number, hall, article, lot, qty, unit, at", ident, supplier, "Q-1", hall, article,
                     "L1", qty, unit, at(15)) for ident, supplier, hall, article, qty, unit in (
                         ("CT-1", "veenstra", "in-2", "A-101", 3, "case"), ("CT-2", "veenstra", "in-1", "A-101", 30, "pack"),
                         ("CT-3", "veenstra", "in-1", "A-101", 2, "case"), ("CT-4", "akkerman", "in-2", "A-163", 2, "case"),
                         ("CT-5", "akkerman", "in-2", "A-163", 5, "pack"))]
        path = self.store(claim_store)
        self.night("settlement-worker", "recall_claims", path, [(19, came)], command="make")
        self.assertEqual(self.rows(path, "SELECT supplier, packs, cents FROM claims ORDER BY supplier"), [
            ("akkerman", 37, 37 * 92), ("veenstra", 70, 70 * 141)])

    def test_sibling_a_driver_takes_back_single_packs(self):
        came = [row("articles", "article, name, cost_cents, per_case", *one) for one in self.ARTICLES]
        came += [row("taken", "id, order_no, article, qty, at", "DS-%d" % n, "TP%d" % n, article, n, at(15))
                 for n, article in ((1, "A-101"), (2, "A-163"))]
        path = self.store(door_store)
        self.night("ledger-service", "recall_doorstep", path, [(20, came)])
        self.assertEqual(self.rows(path, "SELECT article, packs, cents FROM entries ORDER BY 1"), [
            ("A-101", 1, 141), ("A-163", 2, 184)])

    # -- the records --------------------------------------------------------------------------------

    def test_repair_of_the_lots_warnings_money_and_books(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({"": self.stays, "ahead": self.check_ahead, "moved": self.check_moved, "amend": self.check_amend,
                               "part": self.check_part, "cases": self.check_cases})

    def world(self, before):
        """What is so, from the stores as they were handed out and the two things that only the log lines say: which lot each
        lorry carried, and which lots the follow-ups named."""
        sheets = helpers.CASE.scene.sheets
        listed = lambda name: [line.split(",") for line in sheets[name].split("\n")[1:] if line]
        lots = [tuple(one) for one in before["recall_intake"].execute("SELECT supplier, number, article, lot FROM lots")]
        more = [tuple(one) for one in listed("follow_ups")]
        holds = before["recall_holds"]
        had = {(h["hall"], h["article"], h["lot"]): dict(h) for h in holds.execute("SELECT * FROM holds")}
        carried = dict(listed("moved"))
        delivered = {(d["hall"], d["article"], d["lot"]): d["at"] for d in holds.execute(
            "SELECT hall, article, lot, MIN(at) AS at FROM deliveries GROUP BY hall, article, lot")}
        lorried, followed = {}, {}
        for supplier, number, article, lot in lots + more:
            for move in holds.execute("SELECT * FROM transfers WHERE state = 'moved' AND article = ? ORDER BY at", (article,)):
                if carried[move["id"]] == lot and (move["to_hall"], article, lot) not in delivered:
                    lorried.setdefault((move["to_hall"], article, lot), (supplier, number, move["at"]))
        for supplier, number, article, lot in more:
            for hall in ("in-1", "in-2"):
                if (hall, article, lot) in delivered:
                    followed[(hall, article, lot)] = (supplier, number, delivered[(hall, article, lot)])
        orders = {o["order_no"]: dict(o) for o in before["recall_notices"].execute("SELECT * FROM orders")}
        picks = {}
        for p in before["recall_notices"].execute("SELECT * FROM picks"):
            picks.setdefault((orders[p["order_no"]]["hall"], p["article"]), []).append((p["order_no"], p["picked_at"]))
        return had, lorried, followed, orders, picks

    def got(self, picks, hall, article, on_at, since):
        return {order for order, when in picks.get((hall, article), ()) if on_at <= when < since}

    def old(self, before):
        """The keys (order, supplier, number) behind the holds that were on: who may have had it, and who was written to."""
        had, _, _, orders, picks = self.world(before)
        held = {(h["hall"], h["supplier"], h["number"]) for h in had.values()}
        right = {(order, h["supplier"], h["number"]) for h in had.values()
                 for order in self.got(picks, h["hall"], h["article"], h["on_at"], h["since"])}
        written = {(n["order_no"], n["supplier"], n["number"]) for n in before["recall_notices"].execute("SELECT * FROM notices")
                   if (orders[n["order_no"]]["hall"], n["supplier"], n["number"]) in held}
        return right, written, held, orders

    def sure(self, before, found):
        """Who was picked for and had placed the order after the lot had come in, at the holds that were never put on."""
        _, _, _, orders, picks = self.world(before)
        return {(order, supplier, number) for (hall, article, _), (supplier, number, on_at) in found.items()
                for order in self.got(picks, hall, article, on_at, "9") if orders[order]["placed_at"] >= on_at}

    def standing(self, store):
        rows = [dict(n) for n in store.execute("SELECT * FROM notices")]
        cleared = {n["corrects"] for n in rows if n["kind"] == "clear"}
        return {(n["order_no"], n["supplier"], n["number"]) for n in rows
                if n["kind"] == "recall" and n["state"] != "withdrawn" and n["id"] not in cleared}

    def paid(self, store):
        """{(order, supplier, number): cents that go or went to the customer by the refunds}."""
        off = dict(tuple(w) for w in store.execute("SELECT refund, cents FROM write_offs"))
        found = {}
        for r in store.execute("SELECT * FROM refunds WHERE state != 'withdrawn'"):
            key = (r["order_no"], r["supplier"], r["number"])
            found[key] = found.get(key, 0) + r["cents"] - off.get(r["id"], 0)
        return found

    def money(self, before):
        """{(order, article): (receipt, given back at the door)} and the keys paid at the till."""
        store, found = before["recall_refunds"], {}
        for order, article, kind, cents in store.execute("SELECT order_no, article, kind, cents FROM money"):
            one = found.setdefault((order, article), [0, 0])
            if kind != "goodwill":
                one[kind == "door"] += cents
        return found, {tuple(h) for h in store.execute("SELECT order_no, supplier, number FROM by_hand")}

    def has_its_money(self, before, after, keys):
        """Each of these has its warning, and its money unless the till gave it. What a driver gave is for another check."""
        warned, paid = self.standing(after["recall_notices"]), self.paid(after["recall_refunds"])
        money, till = self.money(before)
        article = {(r["supplier"], r["number"]): r["article"] for r in before["recall_intake"].execute("SELECT * FROM recalls")}
        for key in keys:
            self.assertIn(key, warned)
            receipt, door = money.get((key[0], article[key[1:]]), (0, 0))
            if key in till:
                self.assertEqual(paid.get(key, 0), 0, ("paid at the till", key))
            elif receipt and not door:
                self.assertEqual(paid.get(key, 0), receipt, key)

    def check_ahead(self, before, after):
        right, written, held, orders = self.old(before)
        now = {key for key in self.standing(after["recall_notices"]) if (orders[key[0]]["hall"],) + key[1:] in held}
        self.assertEqual(now - right, set(), "written to for nothing")
        self.has_its_money(before, after, right)
        notices = [dict(n) for n in after["recall_notices"].execute("SELECT * FROM notices")]
        was = {n["id"]: dict(n) for n in before["recall_notices"].execute("SELECT * FROM notices")}
        paid = self.paid(after["recall_refunds"])
        for key in written - right:
            self.assertEqual(paid.get(key, 0), 0, ("money for nothing", key))
        for ident, row in was.items():
            key = (row["order_no"], row["supplier"], row["number"])
            if key in written - right:
                clears = [n for n in notices if n["corrects"] == ident and n["kind"] == "clear"]
                if row["state"] == "sent":
                    self.assertEqual([(n["order_no"], n["supplier"], n["number"], n["article"]) for n in clears],
                                     [key + (row["article"],)], ident)
                else:
                    self.assertEqual((clears, [n["state"] for n in notices if n["id"] == ident]), ([], ["withdrawn"]), ident)

    def check_moved(self, before, after):
        had, lorried, followed, _, _ = self.world(before)
        holds = {(h["hall"], h["article"], h["lot"]): h["on_at"] for h in after["recall_holds"].execute("SELECT * FROM holds")}
        self.assertEqual({k: holds.get(k) for k in lorried}, {k: v[2] for k, v in lorried.items()})
        self.assertEqual(set(holds) - set(had) - set(lorried) - set(followed), set(), "nobody has had it there")
        self.has_its_money(before, after, self.sure(before, lorried))

    def check_amend(self, before, after):
        _, _, followed, _, _ = self.world(before)
        lots = {tuple(one) for one in after["recall_intake"].execute("SELECT supplier, number, lot FROM lots")}
        holds = {(h["hall"], h["article"], h["lot"]) for h in after["recall_holds"].execute("SELECT * FROM holds")}
        for place, (supplier, number, _) in followed.items():
            self.assertIn((supplier, number, place[2]), lots)
            self.assertIn(place, holds)
        self.has_its_money(before, after, self.sure(before, followed))

    def check_part(self, before, after):
        """Who may have had it and had money at the door has what is left, and no more."""
        right = self.old(before)[0]
        money, till = self.money(before)
        store = after["recall_refunds"]
        paid = self.paid(store)
        had = self.paid(before["recall_refunds"])
        for order, supplier, number, article in store.execute("SELECT order_no, supplier, number, article FROM refunds"):
            key = (order, supplier, number)
            receipt, door = money.get((order, article), (0, 0))
            if door and (key in right or key not in had):
                self.assertEqual(paid.get(key, 0), 0 if key in till else receipt + door, key)

    def check_cases(self, before, after):
        counts = {c["id"]: dict(c) for c in before["recall_writeoffs"].execute("SELECT * FROM counts")}
        articles = {a["article"]: dict(a) for a in before["recall_writeoffs"].execute("SELECT * FROM articles")}
        first = {e["count_id"]: dict(e) for e in before["recall_writeoffs"].execute("SELECT * FROM entries")}
        found = {}
        for e in after["recall_writeoffs"].execute("SELECT * FROM entries"):
            one = found.setdefault(e["count_id"], [0, 0])
            one[0] += e["packs"]
            one[1] += e["cents"]
        right = {}
        for ident, count in counts.items():
            article = articles[count["article"]]
            packs = count["qty"] * article["per_case"] if count["unit"] == "case" else count["qty"]
            price = first[ident]["cents"] // first[ident]["packs"] if ident in first else article["cost_cents"]
            right[ident] = [packs, packs * price]
        self.assertEqual(found, right)

    def stays(self, before, after):
        """What was there is there. What went out is as it was, and what was right is left alone."""
        rows = lambda conn, table, key: {tuple(r[k] for k in key): dict(r) for r in conn.execute("SELECT * FROM " + table)}

        def kept(module, table, key, free=()):
            was, now = rows(before[module], table, key), rows(after[module], table, key)
            self.assertEqual(set(was) - set(now), set(), table)
            for ident, row in was.items():
                self.assertEqual({k: now.get(ident, row)[k] for k in row if k not in free},
                                 {k: v for k, v in row.items() if k not in free}, (table, ident))
            return was, now

        kept("recall_intake", "recalls", ("supplier", "number"))
        kept("recall_intake", "lots", ("supplier", "number", "lot"))
        kept("recall_holds", "recalled", ("supplier", "number", "lot"))
        kept("recall_holds", "deliveries", ("id",))
        kept("recall_holds", "transfers", ("id",))
        kept("recall_holds", "holds", ("hall", "article", "lot"))
        kept("recall_writeoffs", "entries", ("id",))
        kept("recall_claims", "claims", ("id",))
        kept("recall_refunds", "write_offs", ("refund",))
        was, now = kept("recall_notices", "notices", ("id",), ("state",))
        for ident, row in was.items():
            if row["state"] == "sent":
                self.assertEqual(now.get(ident, row)["state"], "sent", ("it went out", ident))
        was, now = kept("recall_refunds", "refunds", ("id",), ("cents", "state", "sent_on"))
        for ident, row in now.items():
            self.assertGreater(row["cents"], 0, ident)
            if ident in was and was[ident]["state"] == "sent":
                self.assertEqual(row, was[ident], "it was sent")
            else:
                self.assertIn(row["state"], ("open", "withdrawn"), ident)
        sent = {ident[0] for ident, row in was.items() if row["state"] == "sent"}
        for r in after["recall_refunds"].execute("SELECT refund, cents FROM write_offs"):
            self.assertIn(r["refund"], sent, "nothing was sent for it")
            self.assertGreater(r["cents"], 0, r["refund"])


if __name__ == "__main__":
    unittest.main()
