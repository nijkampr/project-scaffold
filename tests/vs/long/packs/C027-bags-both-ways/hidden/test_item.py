import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.bag_charges import store as charge_store
from checkout_api.bag_handins import store as handin_store
from ledger_service.bag_books import store as book_store
from ledger_service.bag_stock import store as stock_store
from settlement_worker.bag_credits import store as credit_store
from settlement_worker.bag_damages import store as damage_store
from settlement_worker.bag_levy import store as levy_store

CENTS = {"paper": 30, "paper-big": 45, "cool": 100}
LEVY, BAG, TORN = 15, 100, 100
DAYS = ["2026-04-%02d" % day for day in range(10, 18)]


class Item(unittest.TestCase):
    """Messages go in by the command of a module and the nights run as the night runs them. What a function in them is called
    or takes is up to whoever puts it right."""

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

    def take(self, repo, module, path, *batches, then=()):
        """Each batch of messages in a run of its own, then the commands of then: (command, day)."""
        steps, name = [], "%s.%s" % (repo.replace("-", "_"), module)
        for n, batch in enumerate(batches):
            file = "%s.%d.json" % (path, n)
            with open(file, "w", encoding="utf-8") as handle:
                json.dump(batch, handle)
            steps.append([name, "--store", path, "take", "--file", file])
        steps += [[name, "--store", path, command, "--day", day] for command, day in then]
        helpers.play(repo, path, steps, {"bag_charges:cents." + kind: cents for kind, cents in CENTS.items()})

    # -- the charges

    def listed(self, msg, order, hall="utr", day=0, **bags):
        return {"type": "packed", "msg": msg, "order": order, "customer": "CU-00001", "hall": hall,
                "bags": {kind.replace("_", "-"): n for kind, n in bags.items()}, "at": DAYS[day] + "T08:00:00Z"}

    def off(self, order, day=0):
        return {"type": "cancel", "order": order, "at": DAYS[day] + "T09:00:00Z"}

    def owed(self, *batches, then=()):
        """{order: cents still owed or paid} after the messages."""
        path = self.store(charge_store)
        self.take("checkout-api", "bag_charges", path, *batches, then=then)
        return dict(self.rows(path, "SELECT order_no, SUM(CASE WHEN state = 'dropped' THEN 0 ELSE cents END - COALESCE((SELECT "
                                    "r.cents FROM repayments r WHERE r.charge = charges.id), 0)) FROM charges GROUP BY order_no "
                                    "ORDER BY order_no"))

    def test_cause_cancel_nothing_is_owed_whenever_it_is_called_off(self):
        lists = [self.listed("PL-1", "BG1", cool=1), self.listed("PL-2", "BG1", "til", cool=2),
                 self.listed("PL-3", "BG2", paper=2), self.listed("PL-4", "BG3", paper=1)]
        cancel = [self.off("BG1"), self.off("BG3")]
        for batches, then in ((([*lists], cancel), ()), ((cancel, lists), ()), ((lists[:1], cancel, lists[1:]), ())):
            got = self.owed(*batches, then=then)
            self.assertEqual([got.get(order, 0) for order in ("BG1", "BG2", "BG3")], [0, 60, 0], batches)

    def test_cause_cancel_what_was_collected_goes_back_once(self):
        path = self.store(charge_store)
        self.take("checkout-api", "bag_charges", path, [self.listed("PL-1", "BG1", paper=2, cool=1),
                                                       self.listed("PL-2", "BG2", paper=1)], then=[("collect", DAYS[1])])
        self.take("checkout-api", "bag_charges", path, [self.off("BG1", 1)], [self.off("BG1", 2)])
        self.assertEqual(self.rows(path, "SELECT order_no, state, cents, (SELECT COALESCE(SUM(r.cents), 0) FROM repayments r "
                                         "WHERE r.charge = c.id) FROM charges c ORDER BY order_no, cents"),
                         [("BG1", "collected", 60, 60), ("BG1", "collected", 100, 100), ("BG2", "collected", 30, 0)])

    # -- the hand-ins

    def message(self, msg, device="HH-01", day=0, scan=1, order="BG1", cool=2):
        return {"msg": msg, "device": device, "day": DAYS[day], "scan": scan, "order": order, "customer": "CU-00001",
                "cool": cool, "at": DAYS[day] + "T%02d:00:00Z" % (10 + int(msg[3:]) % 10)}

    def test_cause_retry_a_scan_that_is_sent_again(self):
        path = self.store(handin_store)
        self.take("checkout-api", "bag_handins", path, [
            self.message("HM-1"), self.message("HM-2"), self.message("HM-1")],
            [self.message("HM-3"), self.message("HM-4", device="HH-02"), self.message("HM-5", day=1),
             self.message("HM-6", scan=2), self.message("HM-7", scan=3, order="BG2")])
        kept = self.rows(path, "SELECT msg FROM handins WHERE msg NOT IN (SELECT msg FROM voids)")
        one = {"HM-1", "HM-2", "HM-3"}
        self.assertEqual((len(one & {m for m, in kept}), sorted(m for m, in kept if m not in one)),
                         (1, ["HM-4", "HM-5", "HM-6", "HM-7"]))

    # -- the credits

    def credited(self, had, handins, days=(1, 2, 3, 4, 5)):
        """had: (order, customer, cool, index of the day), handins: (msg, order, customer, cool, index of the day). Returns
        {msg: cents} after a run each night."""
        path, batches = self.store(credit_store), []
        for index in range(max(days)):
            batches.append(
                [{"type": "delivered", "order": o, "customer": c, "cool": n, "day": DAYS[d]} for o, c, n, d in had if d == index]
                + [{"type": "handin", "msg": m, "order": o, "customer": c, "cool": n, "day": DAYS[d]}
                   for m, o, c, n, d in handins if d == index])
        for index in days:
            self.take("settlement-worker", "bag_credits", path, batches[index - 1], then=[("run", DAYS[index])])
        return {m: c for m, c in self.rows(path, "SELECT msg, SUM(cents) FROM credits WHERE state != 'dropped' GROUP BY msg")}

    def test_cause_habit_all_the_bags_at_once(self):
        had = [("BG1", "CU-1", 2, 0), ("BG2", "CU-1", 3, 1), ("BG3", "CU-1", 2, 2), ("BG4", "CU-2", 4, 1)]
        self.assertEqual((self.credited(had, [("HM-1", "BG3", "CU-1", 5, 2)]),
                          self.credited(had[:3], [("HM-1", "BG3", "CU-1", 7, 2)])), ({"HM-1": 500}, {"HM-1": 500}))

    def test_cause_habit_no_bag_is_paid_twice(self):
        had = [("BG1", "CU-1", 3, 0), ("BG2", "CU-1", 1, 1), ("BG3", "CU-1", 1, 3), ("BG5", "CU-1", 1, 4)]
        self.assertEqual(self.credited(had, [("HM-1", "BG2", "CU-1", 2, 1), ("HM-2", "BG3", "CU-1", 1, 3),
                                             ("HM-3", "BG3", "CU-1", 1, 3), ("HM-4", "BG5", "CU-1", 3, 4)]),
                         {"HM-1": 200, "HM-2": 100, "HM-3": 100, "HM-4": 100})

    def test_cause_habit_a_bag_of_somebody_else_does_not_count(self):
        had = [("BG1", "CU-1", 1, 0), ("BG2", "CU-2", 4, 0), ("BG3", "CU-1", 2, 1)]
        self.assertEqual(self.credited(had, [("HM-1", "BG3", "CU-1", 4, 1), ("HM-2", "BG3", "CU-3", 2, 1)]), {"HM-1": 100})

    # -- the levy

    def filed(self, packed, delivered, nights=(1, 2, 3, 4)):
        """packed: (order, hall, bags, index of the day), delivered: (order, index of the day). Returns {day: bags} to the
        council, with the amendments."""
        path = self.store(levy_store)
        for index in nights:
            came = [{"type": "packed", "order": o, "hall": h, "bags": b, "at": DAYS[d] + "T20:00:00Z"}
                    for o, h, b, d in packed if d == index - 1] + [
                {"type": "delivered", "order": o, "at": DAYS[d] + "T11:00:00Z"} for o, d in delivered if d == index - 1]
            self.take("settlement-worker", "bag_levy", path, came, then=[("run", DAYS[index])])
        found = dict(self.rows(path, "SELECT day, bags FROM days"))
        for day, bags in self.rows(path, "SELECT day, bags FROM amendments"):
            found[day] += bags
        cents = dict(self.rows(path, "SELECT day, cents FROM days"))
        for day, extra in self.rows(path, "SELECT day, cents FROM amendments"):
            cents[day] += extra
        self.assertEqual(cents, {day: bags * LEVY for day, bags in found.items()})
        return {day: bags for day, bags in found.items() if bags}

    def test_cause_door_the_day_a_bag_reaches_the_door(self):
        packed = [("BG1", "utr", {"paper": 2, "cool": 3}, 0), ("BG2", "utr", {"paper": 1}, 1), ("BG3", "utr", {"paper": 4}, 0),
                  ("BG4", "utr", {"paper": 1, "paper-big": 2}, 0), ("BG4", "til", {"paper": 1, "cool": 1}, 0),
                  ("BG4", "utr", {"paper": 1, "paper-big": 2}, 0), ("BG5", "utr", {"paper": 7}, 1)]
        delivered = [("BG1", 1), ("BG2", 1), ("BG4", 2), ("BG5", 2)]
        self.assertEqual(self.filed(packed, delivered), {DAYS[1]: 3, DAYS[2]: 11})

    # -- the books

    def test_cause_large_only_a_cool_bag_is_lent(self):
        path = self.store(book_store)
        conn = sqlite3.connect(path)
        with conn:
            conn.executemany("INSERT INTO incoming (ref, order_no, hall, kind, bags, cents, day) VALUES (?, 'BG1', ?, ?, ?, ?, ?)",
                             [("BC-%d" % n, hall, kind, bags, cents, DAYS[0]) for n, (hall, kind, bags, cents) in enumerate((
                                 ("utr", "paper", 2, 60), ("utr", "paper-big", 2, 90), ("til", "paper-xl", 1, 70),
                                 ("til", "cool", 1, 100), ("utr", "cool-big", 1, 180)), 1)])
        conn.close()
        helpers.play("ledger-service", path, [["ledger_service.bag_books", "--store", path, "book", "--day", day]
                                               for day in DAYS[1:3]])
        self.assertEqual(self.rows(path, "SELECT ref, account, SUM(cents) FROM entries GROUP BY ref, account ORDER BY ref, "
                                         "account"),
                         [("BC-1", "income", 30), ("BC-1", "levy", 30), ("BC-2", "income", 60), ("BC-2", "levy", 30),
                          ("BC-3", "income", 55), ("BC-3", "levy", 15), ("BC-4", "held", 100), ("BC-5", "held", 180)])

    def test_cause_hall_each_charge_stands_with_the_hall_that_packed_it(self):
        path = self.store(book_store)
        came = [("BC-1", "BG1", "utr", "paper"), ("BC-2", "BG1", "til", "cool"), ("BC-3", "BG1", "til", "paper"),
                ("BC-4", "BG2", "til", "cool"), ("BC-5", "BG3", "til", "paper"), ("BC-6", "BG3", "utr", "cool"),
                ("BC-7", "BG1", "hgl", "cool")]
        conn = sqlite3.connect(path)
        with conn:
            conn.executemany("INSERT INTO incoming (ref, order_no, hall, kind, bags, cents, day) VALUES (?, ?, ?, ?, 1, 100, ?)",
                             [row + (DAYS[0],) for row in came[:4]] + [row + (DAYS[1],) for row in came[4:]])
        conn.close()
        helpers.play("ledger-service", path, [["ledger_service.bag_books", "--store", path, "book", "--day", day]
                                              for day in DAYS[1:3]])
        self.assertEqual(self.rows(path, "SELECT ref, hall, SUM(cents) FROM entries GROUP BY ref, hall ORDER BY ref, hall"),
                         [(ref, hall, 100) for ref, _, hall, _ in came])

    # -- the sibling and the look-alike

    def test_sibling_a_torn_bag_that_is_sent_again(self):
        path = self.store(damage_store)
        torn = lambda msg, device="HH-01", day=0, scan=1: {"msg": msg, "device": device, "day": DAYS[day], "scan": scan,
                                                          "order": "BG1", "at": DAYS[day] + "T1%s:00:00Z" % msg[-1]}
        self.take("settlement-worker", "bag_damages", path, [torn("TB-1"), torn("TB-2")],
                  [torn("TB-3"), torn("TB-4", "HH-02"), torn("TB-5", day=1), torn("TB-6", scan=2), torn("TB-1")],
                  then=[("run", DAYS[2]), ("run", DAYS[3])])
        self.assertEqual(self.rows(path, "SELECT COUNT(*), SUM(cents) FROM goodwill"), [(4, 4 * TORN)])

    def test_sibling_two_stacks_with_the_same_number(self):
        path = self.store(stock_store)
        stack = lambda msg, bags: {"msg": msg, "device": "SC-utr", "scan": 3, "hall": "utr", "kind": "paper", "bags": bags,
                                   "day": DAYS[0]}
        self.take("ledger-service", "bag_stock", path, [stack("SS-1", 50), stack("SS-2", 50), stack("SS-1", 50)],
                  [stack("SS-2", 50)], then=[("run", DAYS[1])])
        self.assertEqual(self.rows(path, "SELECT SUM(bags) FROM stock"), [(100,)])

    # -- the records

    def test_repair_of_what_the_faults_spoiled(self):
        on = lambda check, *stores: lambda before, after: check(*[c for name in stores for c in (before[name], after[name])])
        helpers.CASE.repaired({
            "": self.check_left_alone,
            "hall": on(self.check_hall, "bag_books"), "cancel": on(self.check_cancel, "bag_charges"),
            "retry": on(self.check_retry, "bag_handins", "bag_credits"), "habit": on(self.check_habit, "bag_credits"),
            "door": on(self.check_levy, "bag_levy"), "large": on(self.check_books, "bag_books")})

    def sheet(self, name):
        lines = helpers.CASE.scene.sheets[name].strip().split("\n")
        return [dict(zip(lines[0].split(","), line.split(","))) for line in lines[1:]]

    def check_left_alone(self, before, after):
        """What was there is there, what has gone out stays as it was, and what is added is as the pages say."""
        bad = []

        def kept(store, table, key, fixed=lambda row: row):
            """{key: row} of before and of now. A row that went, or changed in what is fixed of it, is noted."""
            was, now = [{r[key]: dict(r) for r in c[store].execute("SELECT * FROM " + table)} for c in (before, after)]
            for ident, row in was.items():
                if ident not in now:
                    bad.append("gone from %s: %s" % (table, ident))
                elif any(now[ident][column] != value for column, value in fixed(row).items()):
                    bad.append("changed in %s: %s" % (table, ident))
            return was, now

        def only(row, *columns):
            return {column: row[column] for column in columns}

        was, now = kept("bag_charges", "charges", "id", lambda r: r if r["state"] == "collected" else only(
            r, "order_no", "customer", "hall", "kind", "bags", "day"))
        bad += ["a new charge that is not open: " + i for i, r in now.items() if i not in was and r["state"] != "open"]
        bad += ["an open charge counts as collected: " + i for i, r in now.items()
                if i in was and was[i]["state"] == "open" and r["state"] == "collected"]
        given, back = kept("bag_charges", "repayments", "charge")
        bad += ["money back that was not paid: " + i for i, r in back.items()
                if i not in given and (now[i]["state"], r["cents"]) != ("collected", now[i]["cents"])]

        sent, held = kept("bag_handins", "handins", "msg", lambda r: only(r, "device", "order_no", "cool", "day", "at"))
        bad += ["a hand-in no driver sent: " + m for m in held if m not in sent]
        kept("bag_handins", "voids", "msg")
        kept("bag_credits", "handins", "msg", lambda r: only(r, "order_no", "customer", "cool", "day"))
        was, now = kept("bag_credits", "credits", "id", lambda r: r if r["state"] == "paid" else only(r, "msg", "customer"))
        bad += ["a new credit that is not open: " + i for i, r in now.items() if i not in was and r["state"] != "open"]
        bad += ["a credit of nothing: " + i for i, r in now.items() if r["cents"] <= 0]
        kept("bag_credits", "write_offs", "credit")
        bad += ["written off and never paid: " + r[0] for r in after["bag_credits"].execute("SELECT credit FROM write_offs")
                if was.get(r[0], {}).get("state") != "paid"]

        was, now = kept("bag_levy", "days", "day", lambda r: r if r["sent_on"] else only(r, "sent_on"))
        kept("bag_levy", "amendments", "id", lambda r: only(r, "day", "bags", "cents"))
        bad += ["an amendment of a day that has not gone: " + r["day"] for r in after["bag_levy"].execute(
            "SELECT day FROM amendments") if not was.get(r["day"], {}).get("sent_on")]
        packs = [sorted(tuple(r) for r in c["bag_levy"].execute("SELECT order_no, hall, kind, bags, bench_day FROM packs"))
                 for c in (before, after)]
        bad += ["what was packed has changed"] if packs[0] != packs[1] else []

        kept("bag_books", "incoming", "ref")
        was, now = kept("bag_books", "entries", "id")
        refs = {r["ref"] for r in was.values()}
        bad += ["it corrects nothing: " + i for i, r in now.items()
                if i not in was and r["ref"] in refs and was.get(r["corrects"], {}).get("ref") != r["ref"]]
        self.assertEqual(bad, [])

    def owing(self, new):
        """{order: {kind: cents}} now, what is dropped or given back taken off."""
        back = dict(tuple(r) for r in new.execute("SELECT charge, cents FROM repayments"))
        found = {}
        for row in new.execute("SELECT * FROM charges"):
            cents = (0 if row["state"] == "dropped" else row["cents"]) - back.get(row["id"], 0)
            if cents:
                kinds = found.setdefault(row["order_no"], {})
                kinds[row["kind"]] = kinds.get(row["kind"], 0) + cents
        return found

    def check_cancel(self, old, new):
        now = self.owing(new)
        self.assertEqual([(o, now[o]) for o, in old.execute("SELECT order_no FROM cancels") if o in now], [])

    def scans(self):
        """The hand-ins of the log lines: [the msgs of one scan]."""
        found = {}
        for line in self.sheet("scans"):
            found.setdefault((line["device"], line["day"], line["scan"]), []).append(line["msg"])
        return list(found.values())

    def got(self, conn):
        """{msg: cents} the customer has or gets."""
        found = {}
        for row in conn.execute("SELECT * FROM credits WHERE state != 'dropped'"):
            found[row["msg"]] = found.get(row["msg"], 0) + row["cents"]
        for row in conn.execute("SELECT c.msg, w.cents FROM write_offs w JOIN credits c ON c.id = w.credit").fetchall():
            found[row[0]] = found.get(row[0], 0) - row[1]
        return found

    def check_retry(self, was_handins, now_handins, old, new):
        """One hand-in and one credit for a scan, however often it was sent."""
        void = {r[0] for r in now_handins.execute("SELECT msg FROM voids")}
        got, cool = self.got(new), dict(tuple(r) for r in old.execute("SELECT msg, cool FROM handins"))
        bad = []
        for msgs in self.scans():
            counted = len(set(msgs) - void), sum(got.get(m, 0) for m in msgs)
            if len(msgs) > 1 and counted != (1, cool[msgs[0]] * BAG) or len(msgs) == 1 and msgs[0] in void:
                bad.append((msgs, counted))
        self.assertEqual(bad, [])

    def check_habit(self, old, new):
        """Every bag that was handed back is paid, but what support paid from the till."""
        got, had = self.got(new), self.got(old)
        till = {r["msg"] for r in old.execute("SELECT * FROM by_hand")}
        again = {m for msgs in self.scans() for m in msgs if len(msgs) > 1}
        due = {r["msg"]: had.get(r["msg"], 0) if r["msg"] in till else r["cool"] * BAG
               for r in old.execute("SELECT * FROM handins") if r["msg"] not in again}
        self.assertEqual({m: got.get(m, 0) for m in due}, due)

    def check_levy(self, old, new):
        """The council gets for each day what reached a door that day. Which orders did is in the log lines."""
        arrived = {line["order"]: line["day"] for line in self.sheet("delivered")}
        right = {}
        for row in old.execute("SELECT * FROM packs"):
            day = arrived.get(row["order_no"], row["bench_day"] if row["delivered"] else None)
            if day:
                right[day] = right.get(day, 0) + row["bags"]
        found = {}
        for table in ("days", "amendments"):
            for row in new.execute("SELECT day, bags, cents FROM " + table):
                bags, cents = found.get(row["day"], (0, 0))
                found[row["day"]] = bags + row["bags"], cents + row["cents"]
        days = sorted(d for d in set(right) | set(found) if d <= helpers.CASE.scene.day(0))
        self.assertEqual({d: found.get(d, (0, 0)) for d in days},
                         {d: (right.get(d, 0), right.get(d, 0) * LEVY) for d in days})

    def check_books(self, old, new):
        """The accounts of each charge the books had, in whatever hall: a cool bag is held, every other bag is sold."""
        came = {r["ref"]: r for r in old.execute("SELECT * FROM incoming")}
        found = {}
        for row in new.execute("SELECT ref, account, SUM(cents) FROM entries GROUP BY ref, account"):
            if row[2]:
                found.setdefault(row[0], {})[row[1]] = row[2]
        due = {}
        for ref, in old.execute("SELECT DISTINCT ref FROM entries"):
            row = came[ref]
            levy = row["bags"] * LEVY
            due[ref] = {"held": row["cents"]} if row["kind"].startswith("cool") else {
                "income": row["cents"] - levy, "levy": levy}
        self.assertEqual({r: found.get(r) for r in due}, due)

    def check_hall(self, old, new):
        """Nothing of a charge is left on any account of a hall that did not pack it, and nothing of it is gone."""
        came = {r["ref"]: r for r in old.execute("SELECT * FROM incoming")}
        refs = [r[0] for r in old.execute("SELECT DISTINCT ref FROM entries")]
        away = [tuple(r) for r in new.execute("SELECT ref, hall, account, SUM(cents) FROM entries GROUP BY ref, hall, account")
                if r[3] and r[0] in refs and r[1] != came[r[0]]["hall"]]
        total = dict(tuple(r) for r in new.execute("SELECT ref, SUM(cents) FROM entries GROUP BY ref"))
        self.assertEqual((away, {r: total.get(r) for r in refs}), ([], {r: came[r]["cents"] for r in refs}))
