import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.subst_door import door
from checkout_api.subst_door import store as door_store
from checkout_api.subst_missing import missing
from checkout_api.subst_missing import store as missing_store
from checkout_api.subst_picks import pick
from checkout_api.subst_picks import store as pick_store
from ledger_service.subst_books import store as book_store
from ledger_service.subst_tally import store as tally_store
from settlement_worker.subst_credits import store as credit_store
from settlement_worker.subst_prices import store as price_store

FEE = 35  # what the setting of production says
DAYS = ["2026-04-%02d" % day for day in range(13, 20)]
STRICTNESS = ("any", "capped", "none")


def at(day, clock):
    return "%sT%s:00Z" % (DAYS[day], clock)


def per_pack(rule, short, each, sub_packs, sub_each):
    """What a customer pays for one pack that went in."""
    if rule == "none" or not sub_packs:
        return 0
    return sub_each if rule == "any" else min(sub_each, short * each // sub_packs)


def chosen(before):
    """{order: what it sent}, from the picks store."""
    said = {}
    for row in before["subst_picks"].execute("SELECT * FROM choices"):
        said.setdefault(row["order_no"], []).append((row["at"], row["rule"]))
    return lambda order, moment: max([r for when, r in said.get(order, []) if when <= moment], key=STRICTNESS.index,
                                     default="capped")


class Item(unittest.TestCase):
    """The night jobs run as the night runs them, by their command. What a function in them is called or takes is up to
    whoever puts it right. A message is given to the take of its module, as the released service does."""

    def store(self, module):
        """The path of an empty store."""
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        module.connect(path).close()
        return path

    def rows(self, path, sql, values=()):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql, values)]

    def night(self, repo, module, command, path, nights, settings=None):
        """nights: [(day, [(SQL, values) of what came in before it]), ...]."""
        steps = []
        for day, came in nights:
            steps += [came, ["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command, "--day", day]]
        helpers.play(repo, path, steps, settings)

    def test_cause_consent_the_choice_when_the_line_was_taken(self):
        cases = {  # order: (what it sent, what counts at 12:00)
            "GR1": ([], "capped"),
            "GR2": ([("any", at(0, "09:00")), ("none", at(1, "10:00"))], "none"),
            "GR3": ([("capped", at(0, "09:00")), ("any", at(0, "09:05"))], "capped"),
            "GR4": ([("any", at(0, "09:00")), ("capped", at(1, "11:59"))], "capped"),
            "GR5": ([("any", at(0, "09:00")), ("none", at(1, "12:01"))], "any"),
            "GR6": ([("any", at(0, "09:00")), ("capped", at(1, "08:00")), ("none", at(1, "09:00"))], "none"),
            "GR7": ([("none", at(0, "09:00")), ("any", at(0, "09:02"))], "none"),
            "GR8": ([("any", at(0, "09:00"))], "any")}
        path = self.store(pick_store)
        conn = pick_store.connect(path)
        self.addCleanup(conn.close)
        number = 0
        for order, (said, _) in sorted(cases.items()):
            for rule, moment in said:
                number += 1
                conn.execute("INSERT INTO choices (id, order_no, rule, at) VALUES (?, ?, ?, ?)",
                             ("CH-%d" % number, order, rule, moment))
        conn.commit()
        for n, order in enumerate(sorted(cases), 1):
            pick.take(conn, {"msg": "PM-%d" % n, "order_no": order, "line": 1, "hall": "utr", "article": "milk-2l",
                             "supplier": "veldkamp", "packs": 1, "short": 1, "cents_each": 250,
                             "sub_article": "oat-drink-2l", "sub_packs": 1, "sub_cents_each": 310, "at": at(1, "12:00")})
        conn.commit()
        got = dict((order, (rule, sub_packs)) for order, rule, sub_packs in self.rows(
            path, "SELECT order_no, rule, sub_packs FROM picks"))
        self.assertEqual(got, {order: (rule, 0 if rule == "none" else 1) for order, (_, rule) in cases.items()})

    def priced(self, picks, path=None, days=(1, 2)):
        """picks: (id, order, line, packs, short, each, sub_packs, sub_each, rule). Returns {pick: cents} of the price run."""
        path = path or self.store(price_store)
        came = [("INSERT INTO picks (id, order_no, line, packs, short, cents_each, sub_packs, sub_cents_each, rule, picked_at) "
                 "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", row + (at(0, "09:00"),)) for row in picks]
        self.night("settlement-worker", "subst_prices", "run", path,
                   [(DAYS[day], came if index == 0 else []) for index, day in enumerate(days)])
        return dict(self.rows(path, "SELECT pick, SUM(cents) FROM differences GROUP BY pick HAVING SUM(cents) != 0"))

    def test_cause_packs_what_went_in_against_what_was_short(self):
        self.assertEqual(self.priced([
            ("PK-1", "GR1", 1, 3, 1, 290, 1, 340, "any"),      # one of three short, one in
            ("PK-2", "GR2", 1, 1, 1, 290, 2, 160, "any"),      # two small for one, dearer
            ("PK-3", "GR3", 1, 2, 2, 290, 4, 120, "any"),      # two small for one, cheaper
            ("PK-4", "GR4", 1, 1, 1, 290, 2, 160, "capped"),   # dearer and capped
            ("PK-5", "GR5", 1, 3, 2, 290, 4, 120, "capped"),   # cheaper and capped
            ("PK-6", "GR6", 1, 2, 2, 290, 0, 0, "none"),
            ("PK-7", "GR7", 1, 2, 1, 290, 0, 0, "any"),        # nothing to be had
            ("PK-8", "GR8", 1, 1, 1, 290, 1, 340, "capped"),
            ("PK-9", "GR9", 1, 4, 2, 290, 2, 250, "any"),
            ("PK-10", "GR10", 1, 1, 1, 290, 2, 160, "none")]),  # it went in against his choice
            {"PK-1": 50, "PK-2": 30, "PK-3": -100, "PK-5": -100, "PK-6": -580, "PK-7": -290, "PK-9": -80, "PK-10": -290})

    def test_cause_sameday_money_back_before_and_after_the_price_run(self):
        # whole lines and pack for pack, so that the price run has it right with or without the packs that were short
        picks = [("PK-1", "GR1", 1, 1, 1, 290, 1, 340, "any"), ("PK-2", "GR1", 2, 2, 2, 290, 2, 250, "any"),
                 ("PK-3", "GR3", 1, 1, 1, 290, 1, 340, "capped"), ("PK-4", "GR4", 1, 1, 1, 290, 1, 250, "capped"),
                 ("PK-5", "GR5", 1, 1, 1, 290, 1, 290, "any"), ("PK-6", "GR6", 1, 2, 2, 290, 2, 340, "any"),
                 ("PK-7", "GR7", 1, 1, 1, 290, 1, 340, "any")]
        early = [("DM-1", "GR1", 1, 1), ("DM-2", "GR1", 2, 2), ("DM-3", "GR3", 1, 1), ("DM-4", "GR4", 1, 1),
                 ("DM-5", "GR5", 1, 1), ("DM-6", "GR6", 1, 1)]  # the same afternoon
        late = [("DM-7", "GR7", 1, 1), ("DM-8", "GR6", 1, 1)]   # the morning after
        path = self.store(credit_store)
        came = [("INSERT INTO picks (id, order_no, line, short, cents_each, sub_packs, sub_cents_each, rule, picked_at) VALUES "
                 "(?, ?, ?, ?, ?, ?, ?, ?, ?)", (p[0], p[1], p[2], p[4], p[5], p[6], p[7], p[8], at(0, "09:00"))) for p in picks]
        refusal = "INSERT INTO refusals (msg, order_no, line, packs, at) VALUES (?, ?, ?, ?, ?)"
        self.night("settlement-worker", "subst_credits", "run", path,
                   [(DAYS[0], came + [(refusal, row + (at(0, "16:00"),)) for row in early])])
        prices = self.store(price_store)
        self.priced(picks, prices, (1,))
        made = self.rows(prices, "SELECT id, pick, cents FROM differences")
        self.night("settlement-worker", "subst_credits", "run", path, [
            (DAYS[1], [("INSERT INTO differences (id, pick, cents) VALUES (?, ?, ?)", row) for row in made]
             + [(refusal, row + (at(1, "10:00"),)) for row in late]),
            (DAYS[2], []), (DAYS[3], [])])
        got = dict(self.rows(path, "SELECT msg, SUM(cents) FROM credits WHERE state != 'dropped' GROUP BY msg "
                                   "HAVING SUM(cents) != 0"))
        self.assertEqual(got, {"DM-1": 340, "DM-2": 500, "DM-3": 290, "DM-4": 250, "DM-5": 290, "DM-6": 340, "DM-7": 340,
                               "DM-8": 340})

    def test_cause_sameday_nothing_for_what_went_in_against_the_choice(self):
        path = self.store(credit_store)
        self.night("settlement-worker", "subst_credits", "run", path, [(DAYS[0], [
            ("INSERT INTO picks (id, order_no, line, short, cents_each, sub_packs, sub_cents_each, rule, picked_at) VALUES "
             "('PK-1', 'GR1', 1, 1, 290, 1, 340, 'none', ?)", (at(0, "09:00"),)),
            ("INSERT INTO refusals (msg, order_no, line, packs, at) VALUES ('DM-1', 'GR1', 1, 1, ?)", (at(0, "16:00"),))]),
            (DAYS[1], [])])
        self.assertEqual(self.rows(path, "SELECT msg FROM credits WHERE state != 'dropped'"), [])

    def presses(self, module, table, take):
        """The packs that count after a morning and a next day of presses."""
        path = self.store(module)
        conn = module.connect(path)
        self.addCleanup(conn.close)
        for msg, device, tap, order, line, day, clock in (
                ("M-1", "DV-01", 7, "GR1", 1, 0, "11:00"),
                ("M-2", "DV-01", 7, "GR1", 1, 0, "11:01"),   # sent again
                ("M-3", "DV-01", 7, "GR1", 1, 0, "14:30"),   # and again, hours later
                ("M-4", "DV-02", 7, "GR2", 1, 0, "11:00"),   # the same number on another device
                ("M-5", "DV-01", 8, "GR1", 1, 0, "11:00"),   # the next press, the same line
                ("M-6", "DV-01", 7, "GR3", 1, 1, "11:00"),   # the same number the next morning
                ("M-6", "DV-01", 7, "GR3", 1, 1, "11:00")):  # the very message twice
            take(conn, {"msg": msg, "device": device, "tap": tap, "order_no": order, "line": line, "packs": 1,
                        "at": at(day, clock)})
        conn.commit()
        return self.rows(path, "SELECT order_no, SUM(packs) FROM %s WHERE state = 'taken' GROUP BY order_no ORDER BY order_no"
                         % table)

    def test_cause_taps_a_press_counts_once(self):
        self.assertEqual(self.presses(door_store, "refusals", door.take), [("GR1", 2), ("GR2", 1), ("GR3", 1)])

    def test_cause_night_what_is_picked_after_the_run_is_booked(self):
        path = self.store(book_store)

        def short(ident, supplier, hall, packs, moment):
            return ("INSERT INTO shortages (pick, order_no, hall, supplier, article, packs, picked_at) VALUES (?, 'GR1', ?, ?, "
                    "'rice-2kg', ?, ?)", (ident, hall, supplier, packs, moment))

        self.night("ledger-service", "subst_books", "book", path, [
            (DAYS[1], [short("PK-1", "brink", "utr", 1, at(1, "10:00")), short("PK-2", "veldkamp", "alm", 2, at(1, "23:00"))]),
            (DAYS[2], [short("PK-3", "brink", "alm", 3, at(1, "23:45")), short("PK-4", "noorder", "utr", 1, at(2, "01:00")),
                       short("PK-5", "brink", "alm", 1, at(1, "23:50")),
                       ("INSERT INTO waived (pick, who, day) VALUES ('PK-5', 'Noor Haddou', ?)", (DAYS[2],)),
                       short("PK-6", "brink", "utr", 1, at(2, "12:00"))]),
            (DAYS[2], []), (DAYS[3], [])], {"subst_books:fee_cents": FEE})
        self.assertEqual(self.rows(path, "SELECT pick, supplier, SUM(cents) FROM entries GROUP BY pick, supplier ORDER BY pick"), [
            ("PK-1", "brink", FEE), ("PK-2", "veldkamp", 2 * FEE), ("PK-3", "brink", 3 * FEE), ("PK-4", "noorder", FEE),
            ("PK-6", "brink", FEE)])

    def test_sibling_a_missing_pack_counts_once(self):
        self.assertEqual(self.presses(missing_store, "missing", missing.take), [("GR1", 2), ("GR2", 1), ("GR3", 1)])

    def test_sibling_the_tally_still_counts_a_line_that_is_sent_again(self):
        path = self.store(tally_store)
        came = [("INSERT INTO movements (pick, article, packs, at) VALUES (?, 'rice-2kg', ?, ?)", row) for row in (
            ("PK-1", 3, at(1, "10:00")), ("PK-1", -1, at(1, "10:30")), ("PK-2", 2, at(1, "23:45")), ("PK-3", 5, at(2, "00:15")))]
        self.night("ledger-service", "subst_tally", "run", path, [(DAYS[2], came), (DAYS[3], [])])
        self.assertEqual(self.rows(path, "SELECT day, packs FROM totals ORDER BY day"), [(DAYS[1], 4), (DAYS[2], 5)])

    def test_repair_of_the_picks_the_money_and_the_accounts(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.check_all, "consent": lambda b, a: (self.check_rules(b, a), self.check_money(b, a, "consent")),
            "packs": lambda b, a: self.check_money(b, a, "packs"),
            "sameday": lambda b, a: self.check_money(b, a, "sameday"),
            "taps": lambda b, a: (self.check_presses(b, a), self.check_money(b, a, "taps")),
            "night": self.check_accounts})

    # -- what is right, from the records as they were handed out ------------------------------------

    def lines(self, before):
        """{pick: (what a line should have cost in all, the faults that touched it)}, without those settled by hand."""
        repeats = set(helpers.CASE.scene.sheets["repeats"].split()[1:])
        right, refused = chosen(before), {}
        for row in before["subst_door"].execute("SELECT * FROM refusals"):
            refused.setdefault((row["order_no"], row["line"]), []).append(row)
        settled = {r["pick"] for r in before["subst_credits"].execute("SELECT pick FROM by_hand")}
        found = {}
        for row in before["subst_picks"].execute("SELECT * FROM picks"):
            if row["id"] in settled:
                continue
            rule = right(row["order_no"], row["picked_at"])
            each = per_pack(rule, row["short"], row["cents_each"], row["sub_packs"], row["sub_cents_each"])
            presses = refused.get((row["order_no"], row["line"]), [])
            back = sum(p["packs"] for p in presses if p["msg"] not in repeats)
            faults = set()
            if rule != row["rule"]:
                faults.add("consent")
            if row["sub_packs"] and row["sub_packs"] != row["short"] and row["rule"] != "none":
                faults.add("packs")
            if any(p["msg"] in repeats for p in presses):
                faults.add("taps")
            if ("06" <= row["picked_at"][11:13] < "10" and any(p["at"][:10] == row["picked_at"][:10] for p in presses)
                    and each * row["sub_packs"] != row["short"] * row["cents_each"]):
                faults.add("sameday")
            found[row["id"]] = (each * (row["sub_packs"] - back) - row["short"] * row["cents_each"], faults)
        return found

    def net(self, after):
        """{pick: what the records now make it cost: the differences less the money back, with what was let go}."""
        found = {}
        for conn, table, key, sign, live in ((after["subst_prices"], "differences", "difference", 1, ""),
                                             (after["subst_credits"], "credits", "credit", -1, " WHERE state != 'dropped'")):
            for row in conn.execute("SELECT pick, cents FROM %s%s" % (table, live)):
                found[row["pick"]] = found.get(row["pick"], 0) + sign * row["cents"]
            for row in conn.execute("SELECT t.pick, w.cents FROM write_offs w JOIN %s t ON t.id = w.%s" % (table, key)):
                found[row["pick"]] = found.get(row["pick"], 0) + row["cents"]
        return found

    def check_money(self, before, after, fault):
        got, lines = self.net(after), self.lines(before)
        self.assertEqual({p: got.get(p, 0) for p, (_, faults) in lines.items() if faults == {fault}},
                         {p: due for p, (due, faults) in lines.items() if faults == {fault}})

    def check_rules(self, before, after):
        right = chosen(before)
        now = dict(tuple(r) for r in after["subst_picks"].execute("SELECT id, rule FROM picks"))
        for row in before["subst_picks"].execute("SELECT * FROM picks"):
            self.assertEqual(now[row["id"]], right(row["order_no"], row["picked_at"]), row["id"])

    def check_presses(self, before, after):
        repeats = set(helpers.CASE.scene.sheets["repeats"].split()[1:])
        now = dict(tuple(r) for r in after["subst_door"].execute("SELECT msg, state FROM refusals"))
        self.assertEqual({msg for msg, state in now.items() if state != "taken"}, repeats)
        self.assertEqual({now[msg] for msg in repeats}, {"repeat"})

    def check_accounts(self, before, after):
        """One fee for every shortage that was not waived, what was missing booked in the week that is open."""
        old, new = before["subst_books"], after["subst_books"]
        waived = {r["pick"] for r in old.execute("SELECT pick FROM waived")}
        got = {}
        for row in new.execute("SELECT * FROM entries"):
            got[(row["pick"], row["supplier"])] = got.get((row["pick"], row["supplier"]), 0) + row["cents"]
        self.assertEqual(got, {(r["pick"], r["supplier"]): r["packs"] * FEE for r in old.execute("SELECT * FROM shortages")
                               if r["pick"] not in waived})
        open_from = max(r["sent_on"] for r in old.execute("SELECT sent_on FROM statements"))
        was = {r["id"] for r in old.execute("SELECT id FROM entries")}
        for row in new.execute("SELECT * FROM entries"):
            if row["id"] not in was:
                self.assertGreaterEqual(row["day"], open_from, "that week is closed")

    def kept(self, before, after, module, table, key, free=()):
        """The rows of a table that were there are there, and nothing in them has changed but what is in free. Returns
        {key: row} of before and of now."""
        was, now = ({r[key]: dict(r) for r in conns[module].execute("SELECT * FROM " + table)} for conns in (before, after))
        self.assertEqual(set(was) - set(now), set(), "%s of %s is gone" % (table, module))
        for ident, row in was.items():
            here = now.get(ident, row)
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free},
                             "%s %s of %s" % (table, ident, module))
        return was, now

    def check_all(self, before, after):
        self.kept(before, after, "subst_picks", "picks", "id", ("rule",))
        was, now = self.kept(before, after, "subst_door", "refusals", "msg", ("state",))
        self.assertEqual(set(now), set(was), "a refusal that no door sent")
        was, now = self.kept(before, after, "subst_missing", "missing", "msg", ("state",))
        self.assertEqual(set(now), set(was), "a pack that nobody missed")
        # the rows that are in twice may stay or be marked, their ticket leaves that open
        marked = {msg for msg in was if now[msg]["state"] != was[msg]["state"]}
        self.assertEqual(marked - set(helpers.CASE.scene.sheets["missing_repeats"].split()[1:]), set(), "not sent twice")
        self.assertEqual({now[msg]["state"] for msg in marked} - {"repeat"}, set())
        for module, table, same in (("subst_prices", "differences", "pick"), ("subst_credits", "credits", "msg")):
            self.kept(before, after, module, "picks", "id", ("rule",))
            _, offs = self.kept(before, after, module, "write_offs", "difference" if table == "differences" else "credit")
            self.assertEqual([i for i, row in offs.items() if row["cents"] <= 0], [], "nothing to let go")
            was, now = self.kept(before, after, module, table, "id", ("cents", "state"))
            settled = {r["pick"] for r in before["subst_credits"].execute("SELECT pick FROM by_hand")}
            had = {row[same] for row in was.values()}
            for ident, row in now.items():
                old = was.get(ident)
                if old:
                    if old["state"] == "sent" or old["pick"] in settled:
                        self.assertEqual(row, old, "it was sent, or settled")
                    else:
                        self.assertIn(row["state"], ("open", "dropped") if table == "credits" else ("open",), ident)
                    continue
                self.assertNotIn(row["pick"], settled, "support has paid this one")
                self.assertEqual((row["state"], row["sent_on"]), ("open", None), ident)
                if row[same] in had:
                    self.assertEqual(was.get(row["corrects"], {}).get(same), row[same], "it does not correct that one")
                    if table == "differences":
                        self.assertLess(row["cents"], 0, "we do not ask again")
            if table == "credits":
                self.assertEqual([i for i, row in now.items() if row["cents"] <= 0], [], "a credit is above zero")
        self.kept(before, after, "subst_books", "entries", "id")
        self.kept(before, after, "subst_books", "statements", "id")
        self.kept(before, after, "subst_books", "waived", "pick")
        got, lines = self.net(after), self.lines(before)
        off = {p for p, (due, _) in lines.items() if got.get(p, 0) != due}
        self.assertEqual(sorted(p for p in off if not lines[p][1]), [], "lines that nothing was the matter with")
        # a line that two faults touched comes out right once each of them is: judged when the others are
        if all(len(lines[p][1]) > 1 for p in off):
            self.assertEqual(sorted(off), [], "lines that more than one thing was the matter with")


if __name__ == "__main__":
    unittest.main()
