import datetime as dt
import json
import os
import re
import sqlite3
import subprocess
import sys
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

    def tidy(self, path, day):
        helpers.play("checkout-api", path, [[], ["checkout_api.standin_picks", "--store", path, "tidy", "--day", day]])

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

    # -- the job that clears out old turns -------------------------------------------------------------
    def test_cause_cleared_an_old_turn_that_still_counts(self):
        path = self.desk()
        self.turn(path, "AC-1", False, "2025-03-02T19:00:00Z")  # more than a year old
        self.turn(path, "AC-2", False, "2026-03-20T19:00:00Z")
        self.tidy(path, "2026-04-09")
        self.tidy(path, "2026-04-10")
        self.send(path, "SP-1", "2026-04-10T09:00:00Z")
        self.send(path, "SP-2", "2026-04-10T09:00:00Z", "AC-2", "SO2")
        self.assertEqual(self.ok(path), {"SP-1": 0, "SP-2": 0})

    def test_cause_cleared_the_turn_that_came_after_counts(self):
        path = self.desk()
        self.turn(path, "AC-1", False, "2026-01-05T19:00:00Z")
        self.turn(path, "AC-1", True, "2026-02-05T19:00:00Z")
        self.turn(path, "AC-2", True, "2026-01-05T19:00:00Z")
        self.turn(path, "AC-2", False, "2026-02-05T19:00:00Z")
        self.tidy(path, "2026-04-10")
        self.send(path, "SP-1", "2026-04-10T09:00:00Z")
        self.send(path, "SP-2", "2026-04-10T09:00:00Z", "AC-2", "SO2")
        self.assertEqual(self.ok(path), {"SP-1": 1, "SP-2": 0})

    def test_cause_cleared_the_latest_by_its_moment_is_kept(self):
        path = self.desk()
        self.turn(path, "AC-1", False, "2026-02-05T19:00:00Z")
        self.turn(path, "AC-1", True, "2026-01-05T19:00:00Z")  # sent in late
        self.tidy(path, "2026-04-10")
        self.send(path, "SP-1", "2026-04-10T09:00:00Z")
        self.assertEqual(self.ok(path), {"SP-1": 0})

    # -- the night jobs -----------------------------------------------------------------------------
    def line(self, pick, packs, short, cents, qty, sub, off=0, grams=0, ok=1):
        return ("INSERT INTO lines (pick, order_no, line, packs, short, cents_each, sub_qty, sub_cents, ok, grams, off_cents) "
                "VALUES (?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?)", (pick, "O" + pick, packs, short, cents, qty, sub, ok, grams, off)), (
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
        return ("INSERT INTO picks (pick, order_no, line, shop, hall, short, cents_each, sub_qty, sub_cents, ok, at, grams) "
                "VALUES (?, ?, 1, 'ede', 'alm', ?, ?, ?, ?, 1, ?, ?)", (pick, "O" + pick, qty, cents, qty, sub, at, grams))

    def net(self, path):
        return {p: c for p, c in self.rows(path, "SELECT pick, SUM(cents) FROM entries GROUP BY pick") if c}

    def test_cause_weight_by_the_grams(self):
        path = self.store(share_store)
        self.night("ledger-service", "standin_shares", "book", path, [("2026-04-09", [
            ("INSERT INTO deliveries VALUES ('Oa', '2026-04-09')", ()),
            ("INSERT INTO deliveries VALUES ('Ob', '2026-04-09')", ()),
            ("INSERT INTO deliveries VALUES ('Oc', '2026-04-09')", ()),
            ("INSERT INTO deliveries VALUES ('Od', '2026-04-09')", ()),
            self.shop_pick("a", 349, 1199, grams=500), self.shop_pick("b", 349, 1199, grams=333),
            self.shop_pick("c", 299, 1500, grams=300), self.shop_pick("d", 299, 329, qty=2)])])
        self.assertEqual(self.net(path), {"a": 251, "b": 50, "c": 151, "d": 60})

    # -- the transfer -------------------------------------------------------------------------------
    def transfer(self, path, day):
        """Runs the transfer as the hour runs it. Returns what it says it took: (credits, cents)."""
        folder = helpers.repo("settlement-worker")
        done = subprocess.run([sys.executable, "-B", "-m", "settlement_worker.standin_credits", "--store", path, "send", "--day", day],
                              cwd=folder, env=dict(os.environ, PYTHONPATH=folder), capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        return tuple(int(n) for n in re.findall(r"\d+", done.stdout))

    def marked(self, path, day):
        found = self.rows(path, "SELECT COUNT(*), COALESCE(SUM(cents), 0) FROM credits WHERE state = 'sent' AND sent_on = '%s'" % day)
        return found[0]

    def credit_rows(self, path, rows):
        conn = sqlite3.connect(path)
        conn.executemany("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?, ?)", [
            (ident, "SD-" + ident, "SP-" + ident, cents, day, state, on) for ident, cents, day, state, on in rows])
        conn.commit()
        conn.close()

    def test_cause_marked_sent_is_what_the_transfer_took(self):
        path = self.store(credit_store)
        self.credit_rows(path, [("1", 100, "2026-04-03", "sent", "2026-04-06"), ("2", 200, "2026-04-07", "open", None),
                                ("3", 300, "2026-04-10", "open", None), ("4", 400, "2026-04-11", "open", None),
                                ("5", 500, "2026-04-12", "open", None)])
        took = self.transfer(path, "2026-04-13")
        first = self.marked(path, "2026-04-13")
        self.assertEqual(self.rows(path, "SELECT id FROM credits WHERE id IN ('2', '3') AND sent_on = '2026-04-13' ORDER BY id"),
                         [("2",), ("3",)])
        self.assertEqual(self.rows(path, "SELECT sent_on FROM credits WHERE id = '1'"), [("2026-04-06",)])
        later = self.transfer(path, "2026-04-20")
        self.assertEqual((first, self.marked(path, "2026-04-20")), (took, later))
        self.assertEqual(self.rows(path, "SELECT id FROM credits WHERE state = 'sent' AND id != '1' ORDER BY id"),
                         [("2",), ("3",), ("4",), ("5",)])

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
            "": self.stays, "zone": self.zone, "cleared": self.cleared, "offer": self.offer, "reason": self.reason,
            "weight": self.weight, "marked": self.marked_as_sent})

    def gone(self):
        """The turns the night job cleared out, from its log lines: [(account, allowed, at)]."""
        rows = [line.split(",") for line in helpers.CASE.scene.sheets["cleared"].split("\n")[1:] if line]
        return [(account, int(allowed), at) for account, allowed, at in rows]

    def turns(self, before):
        """{account: [(moment, allowed), ...]} of every turn there ever was, kept or cleared out."""
        found = {}
        for row in before["standin_picks"].execute("SELECT account, allowed, at FROM switches"):
            found.setdefault(row["account"], []).append((moment(row["at"]), row["allowed"]))
        for account, allowed, at in self.gone():
            found.setdefault(account, []).append((moment(at), allowed))
        return found

    def truth(self, before):
        """{pick: what it should cost the customer and the shop}, from the records as they were handed out."""
        today = helpers.CASE.scene.day(0)
        desk, deb = before["standin_picks"], before["standin_debits"]
        turns, cleared = self.turns(before), {account for account, _, _ in self.gone()}
        delivered = {r["order_no"]: r["day"] for r in deb.execute("SELECT * FROM deliveries") if r["day"] <= today}
        found = {}
        for p in desk.execute("SELECT * FROM picks"):
            said = [t for t in turns.get(p["account"], ()) if t[0] <= moment(p["at"])]
            ok = max(said)[1] if said else 1
            value = (p["grams"] * p["sub_cents"] + 500) // 1000 if p["grams"] else p["sub_qty"] * p["sub_cents"]
            paid = (p["cents_each"] * p["packs"] - p["off_cents"]) * p["short"] // p["packs"]
            found[p["msg"]] = {
                "was_ok": p["ok"], "ok": ok, "cleared": p["account"] in cleared, "grams": p["grams"], "off": p["off_cents"],
                "qty": p["sub_qty"],
                "debit": min(value, paid) if ok and p["order_no"] in delivered else 0,
                "share": max(0, value - p["cents_each"] * p["short"]) if ok and p["order_no"] in delivered else 0}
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

    def said_no(self, after, found):
        now = dict(after["standin_picks"].execute("SELECT msg, ok FROM picks").fetchall())
        self.assertEqual({m: now[m] for m in found}, {m: 0 for m in found})

    def zone(self, before, after):
        self.said_no(after, self.both(before, after, lambda t: t["was_ok"] and not t["ok"] and not t["cleared"]))

    def cleared(self, before, after):
        self.said_no(after, self.both(before, after, lambda t: t["was_ok"] and not t["ok"] and t["cleared"]))
        # the turn that still counts is back, so that the next line is refused as well
        now = {}
        for row in after["standin_picks"].execute("SELECT account, allowed, at FROM switches"):
            now.setdefault(row["account"], []).append((moment(row["at"]), row["allowed"]))
        turns, accounts = self.turns(before), {account for account, _, _ in self.gone()}
        self.assertEqual({a: max(now.get(a, [(None, None)])) for a in accounts}, {a: max(turns[a]) for a in accounts})

    def offer(self, before, after):
        self.both(before, after, lambda t: t["off"] and t["ok"], share=False)

    def weight(self, before, after):
        self.both(before, after, lambda t: t["grams"] and t["ok"], debit=False)

    def held(self, before):
        """The credits that a transfer marked as sent and did not take."""
        since = helpers.CASE.scene.day(-13)
        return {r["id"] for r in before["standin_credits"].execute(
            "SELECT id FROM credits WHERE state = 'sent' AND sent_on >= ? AND day >= date(sent_on, '-2 days')", (since,))}

    def marked_as_sent(self, before, after):
        held = self.held(before)
        assert held, "the world has none of them"
        now = {r["id"]: (r["state"], r["sent_on"]) for r in after["standin_credits"].execute("SELECT * FROM credits")}
        self.assertEqual({i: now.get(i) for i in held}, {i: ("open", None) for i in held})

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
        truth, held = self.truth(before), self.held(before)
        self.both(before, after, lambda t: not (t["was_ok"] and not t["ok"] or t["off"] or t["grams"]))
        for module, table, key, columns, keep in (
                ("standin_picks", "picks", "msg", "order_no, line, account, article, packs, short, cents_each, off_cents, sub_cents, at",
                 "1"),
                ("standin_picks", "switches", "rowid", "account, allowed, at", "1"),
                ("standin_debits", "debits", "id", "pick, cents, day, state, sent_on", "state = 'sent'"),
                ("standin_debits", "paybacks", "id", "debit, cents, day", "1"),
                ("standin_credits", "credits", "id", "refusal, pick, cents, day", "1"),
                ("standin_credits", "credits", "id", "state, sent_on", "state = 'sent' AND id NOT IN (%s)" % ", ".join(
                    "'%s'" % i for i in sorted(held))),
                ("standin_shares", "entries", "id", "shop, pick, cents, day", "day < (SELECT MAX(sent_on) FROM statements)")):
            sql = "SELECT %s, %s FROM %s WHERE %s"
            was = [tuple(r) for r in before[module].execute(sql % (key, columns, table, keep))]
            ids = {r[0] for r in was}
            now = [tuple(r) for r in after[module].execute(sql % (key, columns, table, "1")) if r[0] in ids]
            self.assertEqual(sorted(now), sorted(was), table)
        # of a pick the switch was against, ok is asked in zone and in cleared
        rows = dict(after["standin_picks"].execute("SELECT msg, ok FROM picks").fetchall())
        kept = [m for m, r in truth.items() if not (r["was_ok"] and not r["ok"])]
        self.assertEqual({m: rows[m] for m in kept}, {m: truth[m]["was_ok"] for m in kept}, "picks")
