import datetime as dt
import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.standin_counter import store as counter_store
from checkout_api.standin_picks import store as pick_store
from ledger_service.standin_shares import store as share_store
from settlement_worker.standin_credits import store as credit_store
from settlement_worker.standin_debits import store as debit_store

MONEY = ("refused", "not_wanted", "allergy")


def moment(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


class Item(unittest.TestCase):
    """The night jobs run as the night runs them, by their command. The messages of the handheld go in by the function the
    service calls for each."""

    def store(self, module):
        """The path of an empty store."""
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        module.connect(path).close()
        return path

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def night(self, repo, module, command, path, nights):
        """nights: [(day, [(SQL, values) of what came in before it]), ...]."""
        steps = []
        for day, came in nights:
            steps += [came, ["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command, "--day", day]]
        helpers.play(repo, path, steps)

    # -- what the handheld sends --------------------------------------------------------------------
    # The messages go in the way they arrive: a file for the command of the service.
    def desk(self):
        return self.store(pick_store)

    def feed(self, path, command, messages):
        with tempfile.NamedTemporaryFile("w", prefix="case-messages.", suffix=".jsonl", delete=False) as handle:
            handle.write("".join(json.dumps(message) + "\n" for message in messages))
        self.addCleanup(os.unlink, handle.name)
        helpers.play("checkout-api", path, [[], ["checkout_api.standin_picks", "--store", path, command, "--file", handle.name]])

    def turn(self, path, account, allowed, at):
        self.feed(path, "switch", [{"account": account, "allowed": allowed, "at": at}])

    def send(self, path, msg, at, account="AC-1", order="SO1", line=1, **more):
        message = {"msg": msg, "order_no": order, "line": line, "account": account, "shop": "ede", "hall": "utr",
                   "article": "A-100", "packs": 2, "short": 1, "cents_each": 299, "sub_article": "A-101", "sub_qty": 1,
                   "sub_cents": 250, "at": at}
        message.update(more)
        self.feed(path, "take", [message])

    def ok(self, path):
        return dict(self.rows(path, "SELECT msg, ok FROM picks"))

    def states(self, path):
        return dict(self.rows(path, "SELECT msg, state FROM picks"))

    def test_cause_zone_a_switch_counts_from_its_moment(self):
        path = self.desk()
        for account, hour, zone in (("AC-1", 10, "+01:00"), ("AC-2", 11, "+02:00")):
            self.turn(path, account, False, "2026-04-10T%02d:50:00%s" % (hour - 1, zone))  # 10 minutes before
            self.send(path, "SP-" + account, "2026-04-10T09:00:00Z", account, "SO" + account)
        self.assertEqual(self.ok(path), {"SP-AC-1": 0, "SP-AC-2": 0})

    def test_cause_zone_a_turn_after_the_line_waits(self):
        path = self.desk()
        self.turn(path, "AC-1", False, "2026-04-10T11:10:00+02:00")  # 10 minutes after
        self.turn(path, "AC-2", False, "2026-04-10T10:00:00Z")
        self.send(path, "SP-1", "2026-04-10T09:00:00Z")
        self.send(path, "SP-2", "2026-04-10T09:00:00Z", "AC-2", "SO2")
        self.send(path, "SP-3", "2026-04-10T12:00:00Z", "AC-3", "SO3")  # another customer
        self.assertEqual(self.ok(path), {"SP-1": 1, "SP-2": 1, "SP-3": 1})

    def test_cause_zone_on_again(self):
        path = self.desk()
        self.turn(path, "AC-1", False, "2026-04-08T18:00:00Z")
        self.turn(path, "AC-1", True, "2026-04-10T10:50:00+02:00")
        self.send(path, "SP-1", "2026-04-10T09:00:00Z")
        self.assertEqual(self.ok(path), {"SP-1": 1})

    def test_cause_zone_the_latest_turn_whatever_came_in_first(self):
        path = self.desk()
        self.turn(path, "AC-1", False, "2026-04-10T08:30:00Z")
        self.turn(path, "AC-1", True, "2026-04-10T09:00:00+02:00")  # 07:00, sent late
        self.send(path, "SP-1", "2026-04-10T09:00:00Z")
        self.assertEqual(self.ok(path), {"SP-1": 0})

    def test_cause_instead_the_first_one_leaves_the_tote(self):
        path = self.desk()
        self.send(path, "SP-1", "2026-04-10T09:00:00Z")
        self.send(path, "SP-2", "2026-04-10T09:00:00Z", line=2)
        self.send(path, "SP-3", "2026-04-10T09:00:00Z", account="AC-2", order="SO2")
        self.send(path, "SP-4", "2026-04-10T09:05:00Z", instead_of="SP-1")
        self.send(path, "SP-4", "2026-04-10T09:05:00Z", instead_of="SP-1")
        self.assertEqual(self.states(path), {"SP-1": "replaced", "SP-2": "in", "SP-3": "in", "SP-4": "in"})

    def test_cause_instead_the_new_one_can_be_taken_out_too(self):
        path = self.desk()
        self.send(path, "SP-4", "2026-04-10T09:00:00Z")
        self.send(path, "SP-5", "2026-04-10T09:05:00Z", instead_of="SP-4")
        self.send(path, "SP-6", "2026-04-10T09:07:00Z", instead_of="SP-5")
        self.assertEqual(self.states(path), {"SP-4": "replaced", "SP-5": "replaced", "SP-6": "in"})

    def test_cause_instead_of_two_articles_the_other_one_stays(self):
        path = self.desk()
        self.send(path, "SP-1", "2026-04-10T09:00:00Z")
        self.send(path, "SP-2", "2026-04-10T09:01:00Z")
        self.send(path, "SP-3", "2026-04-10T09:05:00Z", instead_of="SP-2")
        self.assertEqual(self.states(path), {"SP-1": "in", "SP-2": "replaced", "SP-3": "in"})

    # -- the night jobs -----------------------------------------------------------------------------
    def line(self, pick, packs, short, cents, qty, sub, off=0, grams=0, ok=1, state="in"):
        return ("INSERT INTO lines (pick, order_no, line, packs, short, cents_each, sub_qty, sub_cents, ok, state, grams, off_cents) "
                "VALUES (?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (pick, "O" + pick, packs, short, cents, qty, sub, ok, state, grams, off)), (
            "INSERT INTO deliveries VALUES (?, '2026-04-10')", ("O" + pick,))

    def test_cause_offer_never_more_than_was_paid(self):
        path = self.store(debit_store)
        came = []
        for args in (("a", 3, 1, 199, 1, 189, 100), ("b", 3, 2, 199, 2, 189, 100), ("c", 3, 1, 199, 1, 150, 100),
                     ("d", 3, 1, 199, 1, 229), ("e", 2, 2, 299, 2, 320, 98), ("f", 1, 1, 499, 1, 1199, 0, 333),
                     ("g", 1, 1, 649, 1, 1199, 0, 500)):
            came += self.line(*args)
        self.night("settlement-worker", "standin_debits", "run", path, [("2026-04-10", came)])
        self.assertEqual(dict(self.rows(path, "SELECT pick, cents FROM debits")),
                         {"a": 165, "b": 331, "c": 150, "d": 199, "e": 500, "f": 399, "g": 600})

    def test_cause_reason_every_reason_for_not_wanting_it(self):
        path = self.store(credit_store)
        came = [("INSERT INTO debited VALUES (?, ?, ?)", row) for row in (
            ("P1", 250, 1), ("P2", 250, 1), ("P3", 601, 3), ("P4", 250, 1), ("P5", 250, 1), ("P6", 250, 1), ("P7", 250, 1))]
        came += [("INSERT INTO refusals VALUES (?, ?, ?, ?, ?)", row) for row in (
            ("SD-1", "P1", 1, "not_wanted", "2026-04-10"), ("SD-2", "P2", 1, "allergy", "2026-04-10"),
            ("SD-3", "P3", 1, "refused", "2026-04-10"), ("SD-4", "P4", 1, "damaged", "2026-04-10"),
            ("SD-5", "P5", 1, "kept", "2026-04-10"), ("SD-6", "P6", 1, "not_wanted", "2026-04-10"),
            ("SD-7", "P7", 1, "allergy", "2026-04-11"))]
        came.append(("INSERT INTO by_hand VALUES ('P6', 250, 'x', '2026-04-10')", ()))
        self.night("settlement-worker", "standin_credits", "run", path, [("2026-04-10", came), ("2026-04-10", [])])
        self.assertEqual(self.rows(path, "SELECT refusal, cents FROM credits ORDER BY refusal"),
                         [("SD-1", 250), ("SD-2", 250), ("SD-3", 200)])

    def shop_pick(self, pick, cents, sub, at="2026-04-09T09:00:00Z", qty=1, grams=0):
        return ("INSERT INTO picks (pick, order_no, line, shop, hall, short, cents_each, sub_qty, sub_cents, ok, state, at, grams) "
                "VALUES (?, ?, 1, 'ede', 'alm', ?, ?, ?, ?, 1, 'in', ?, ?)", (pick, "O" + pick, qty, cents, qty, sub, at, grams))

    def net(self, path):
        return {p: c for p, c in self.rows(path, "SELECT pick, SUM(cents) FROM entries GROUP BY pick") if c}

    def test_cause_cancel_a_shop_pays_nothing_for_it(self):
        path = self.store(share_store)
        cancel = [("INSERT INTO cancellations VALUES ('Oa', '2026-04-10T05:30:00Z')", ())]
        self.night("ledger-service", "standin_shares", "book", path, [
            ("2026-04-09", [self.shop_pick("a", 299, 329), self.shop_pick("b", 299, 329)]), ("2026-04-10", cancel),
            ("2026-04-11", [])])
        self.night("ledger-service", "standin_shares", "statement", path, [("2026-04-13", [])])
        self.assertEqual(self.net(path), {"b": 30})
        self.assertEqual(self.rows(path, "SELECT cents FROM statements"), [(30,)])

    def test_cause_cancel_after_the_statement(self):
        path = self.store(share_store)
        self.night("ledger-service", "standin_shares", "book", path, [("2026-04-11", [
            self.shop_pick("a", 299, 329, "2026-04-11T09:00:00Z")])])
        self.night("ledger-service", "standin_shares", "statement", path, [("2026-04-13", [])])
        was = self.rows(path, "SELECT * FROM entries")
        self.night("ledger-service", "standin_shares", "book", path, [("2026-04-13", [
            ("INSERT INTO cancellations VALUES ('Oa', '2026-04-13T05:30:00Z')", ())]), ("2026-04-14", [])])
        self.night("ledger-service", "standin_shares", "statement", path, [("2026-04-20", [])])
        self.assertEqual(self.net(path), {})
        self.assertEqual(self.rows(path, "SELECT * FROM entries WHERE day < '2026-04-13'"), was)

    def test_cause_weight_by_the_grams(self):
        path = self.store(share_store)
        self.night("ledger-service", "standin_shares", "book", path, [("2026-04-09", [
            self.shop_pick("a", 349, 1199, grams=500), self.shop_pick("b", 349, 1199, grams=333),
            self.shop_pick("c", 299, 1500, grams=300), self.shop_pick("d", 299, 329, qty=2)])])
        self.assertEqual(self.net(path), {"a": 251, "b": 50, "c": 151, "d": 60})

    # -- the neighbour ------------------------------------------------------------------------------
    def test_sibling_a_pickup_order_after_an_offer(self):
        path = self.store(counter_store)
        conn = sqlite3.connect(path)
        rows = [("1", "PO1", 3, 1, 199, 1, 189, 100), ("2", "PO1", 3, 2, 199, 2, 189, 100), ("3", "PO2", 3, 1, 199, 1, 150, 100),
                ("4", "PO3", 1, 1, 199, 1, 229, 0), ("5", "PO4", 1, 1, 199, 1, 189, 0)]
        conn.executemany("INSERT INTO lines (pick, order_no, packs, short, cents_each, sub_qty, sub_cents, off_cents) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)
        conn.commit()
        conn.close()
        steps = []
        for order in ("PO1", "PO2", "PO3", "PO4", "PO1"):
            steps += [[], ["checkout_api.standin_counter", "--store", path, "settle", "--order", order, "--day", "2026-04-10"]]
        helpers.play("checkout-api", path, steps)
        self.assertEqual(self.rows(path, "SELECT order_no, cents FROM payments ORDER BY order_no"),
                         [("PO1", 496), ("PO2", 150), ("PO3", 199), ("PO4", 189)])

    # -- the records --------------------------------------------------------------------------------
    def test_repair_of_what_the_six_have_spoiled(self):
        helpers.CASE.repaired({
            "": self.stays, "zone": self.zone, "instead": self.instead, "offer": self.offer, "reason": self.reason,
            "cancel": self.cancel, "weight": self.weight})

    def truth(self, before):
        """{pick: what it should cost the customer and the shop}, from the records as they were handed out."""
        today = helpers.CASE.scene.day(0)
        replaced = set(helpers.CASE.scene.sheets["replaced"].split("\n")[1:]) - {""}
        desk, deb, shop = before["standin_picks"], before["standin_debits"], before["standin_shares"]
        turns = {}
        for row in desk.execute("SELECT account, allowed, at FROM switches"):
            turns.setdefault(row["account"], []).append((moment(row["at"]), row["allowed"]))
        cancelled = {r[0] for r in shop.execute("SELECT order_no FROM cancellations")}
        delivered = {r["order_no"] for r in deb.execute("SELECT * FROM deliveries") if r["day"] <= today}
        found = {}
        for p in desk.execute("SELECT * FROM picks"):
            said = [t for t in turns.get(p["account"], ()) if t[0] <= moment(p["at"])]
            ok = max(said)[1] if said else 1
            out = p["msg"] in replaced or p["state"] != "in"
            value = (p["grams"] * p["sub_cents"] + 500) // 1000 if p["grams"] else p["sub_qty"] * p["sub_cents"]
            paid = (p["cents_each"] * p["packs"] - p["off_cents"]) * p["short"] // p["packs"]
            sold = ok and not out and p["order_no"] not in cancelled
            found[p["msg"]] = {
                "was_ok": p["ok"], "ok": ok, "out": out, "replaced": p["msg"] in replaced, "grams": p["grams"],
                "off": p["off_cents"], "cancelled": p["order_no"] in cancelled, "qty": p["sub_qty"],
                "debit": min(value, paid) if sold and p["order_no"] in delivered else 0,
                "share": max(0, value - p["cents_each"] * p["short"]) if sold and p["at"][:10] <= today else 0}
        return found

    def money(self, after):
        debit, share = {}, {}
        for row in after["standin_debits"].execute("SELECT * FROM debits WHERE state != 'dropped'"):
            back = after["standin_debits"].execute("SELECT COALESCE(SUM(cents), 0) FROM paybacks WHERE debit = ?",
                                                   (row["id"],)).fetchone()[0]
            debit[row["pick"]] = debit.get(row["pick"], 0) + row["cents"] - back
        for row in after["standin_shares"].execute("SELECT pick, cents FROM entries"):
            share[row["pick"]] = share.get(row["pick"], 0) + row["cents"]
        return debit, share

    def both(self, before, after, test, debit=True, share=True):
        truth, (debits, shares) = self.truth(before), self.money(after)
        found = [msg for msg, t in truth.items() if test(t)]
        assert found, "the world has none of them"
        if debit:
            self.assertEqual({m: debits.get(m, 0) for m in found}, {m: truth[m]["debit"] for m in found})
        if share:
            self.assertEqual({m: shares.get(m, 0) for m in found}, {m: truth[m]["share"] for m in found})
        return found

    def zone(self, before, after):
        found = self.both(before, after, lambda t: t["was_ok"] and not t["ok"])
        now = dict(after["standin_picks"].execute("SELECT msg, ok FROM picks").fetchall())
        self.assertEqual({m: now[m] for m in found}, {m: 0 for m in found})

    def instead(self, before, after):
        found = self.both(before, after, lambda t: t["replaced"])
        now = dict(after["standin_picks"].execute("SELECT msg, state FROM picks").fetchall())
        self.assertEqual({m: now[m] for m in found}, {m: "replaced" for m in found})

    def offer(self, before, after):
        self.both(before, after, lambda t: t["off"] and t["ok"] and not t["out"] and not t["cancelled"], share=False)

    def cancel(self, before, after):
        self.both(before, after, lambda t: t["cancelled"], debit=False)

    def weight(self, before, after):
        self.both(before, after, lambda t: t["grams"] and t["ok"] and not t["out"] and not t["cancelled"], debit=False)

    def reason(self, before, after):
        truth, today = self.truth(before), helpers.CASE.scene.day(0)
        had = before["standin_credits"]
        till = {r[0] for r in had.execute("SELECT pick FROM by_hand")}
        known = {r[0] for r in had.execute("SELECT pick FROM debited")}
        right, now = {}, {}
        for scan in had.execute("SELECT * FROM refusals"):
            if scan["pick"] in known and scan["day"] <= today:
                wanted = scan["reason"] in MONEY and scan["pick"] not in till
                right[scan["msg"]] = truth[scan["pick"]]["debit"] * scan["packs"] // truth[scan["pick"]]["qty"] if wanted else 0
                now[scan["msg"]] = after["standin_credits"].execute(
                    "SELECT COALESCE(SUM(cents), 0) FROM credits WHERE refusal = ?", (scan["msg"],)).fetchone()[0]
        self.assertEqual(now, right)

    def stays(self, before, after):
        """What no repair may do to the rest, and to what is done and settled."""
        truth = self.truth(before)
        self.both(before, after, lambda t: not (t["was_ok"] and not t["ok"] or t["replaced"] or t["off"] or t["cancelled"]
                                                or t["grams"]))
        for module, table, key, columns, keep in (
                ("standin_picks", "picks", "msg", "order_no, line, account, article, packs, short, cents_each, off_cents, sub_cents, at",
                 "1"),
                ("standin_debits", "debits", "id", "pick, cents, day, state, sent_on", "state = 'sent'"),
                ("standin_debits", "paybacks", "id", "debit, cents, day", "1"),
                ("standin_credits", "credits", "id", "refusal, pick, cents, day, state, sent_on", "state = 'sent'"),
                ("standin_shares", "entries", "id", "shop, pick, cents, day", "day < (SELECT MAX(sent_on) FROM statements)")):
            sql = "SELECT %s, %s FROM %s WHERE %s"
            was = [tuple(r) for r in before[module].execute(sql % (key, columns, table, keep))]
            ids = {r[0] for r in was}
            now = [tuple(r) for r in after[module].execute(sql % (key, columns, table, "1")) if r[0] in ids]
            self.assertEqual(sorted(now), sorted(was), table)
        # of a pick the switch was against, ok is asked in zone; of one that was taken out again, state in instead
        rows = {r["msg"]: (r["ok"], r["state"]) for r in after["standin_picks"].execute("SELECT msg, ok, state FROM picks")}
        self.assertEqual(
            {m: (None if t["was_ok"] and not t["ok"] else rows[m][0], None if t["replaced"] else rows[m][1])
             for m, t in truth.items()},
            {m: (None if t["was_ok"] and not t["ok"] else t["was_ok"], None if t["replaced"] else "replaced" if t["out"] else "in")
             for m, t in truth.items()}, "picks")
