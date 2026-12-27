import datetime as dt
import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.staff_list import store as list_store
from checkout_api.staff_prices import store as price_store
from ledger_service.staff_payroll import store as pay_store
from settlement_worker.staff_pantry import store as pantry_store
from settlement_worker.staff_room import store as room_store

def following(day):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()


FAULTS = ("leave", "group", "edge", "cap", "carry", "late")


class Item(unittest.TestCase):
    """The jobs run as production runs them, by their command. What a function in them is called or takes is up to whoever
    puts it right."""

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

    # -- the staff list and the prices

    def priced(self, steps):
        """steps: ("notice", message) or ("order", number, staff, at, groups). Returns {order: [(entitled, eligible)]}."""
        people, prices = self.store(list_store), self.store(price_store)
        conn = sqlite3.connect(people)
        with conn:
            conn.executemany("INSERT INTO staff VALUES (?, 'delft', 'active', NULL, '2026-01-01')", [("E-1",), ("E-2",)])
        conn.close()
        for step in steps:
            if step[0] == "notice":
                helpers.play("checkout-api", people, [["checkout_api.staff_list", "--store", people, "notice", "--message",
                                                       json.dumps(step[1])]])
                continue
            _, number, staff, at, groups = step
            order = {"order": number, "staff": staff, "at": at,
                     "lines": [{"sku": "SKU-%d" % n, "group": group, "cents": 500} for n, group in enumerate(groups)]}
            helpers.play("checkout-api", prices, [["checkout_api.staff_prices", "--store", prices, "price", "--list", people,
                                                   "--order", json.dumps(order)]])
        found = {}
        for order, entitled, eligible in self.rows(prices, "SELECT order_no, entitled, eligible FROM priced ORDER BY order_no, line"):
            found.setdefault(order, []).append((entitled, eligible))
        return found

    def leaves(self, at, last_day=None):
        message = {"staff": "E-1", "kind": "leaves", "shop": "delft", "at": at}
        if last_day:
            message["last_day"] = last_day
        return ("notice", message)

    def entitled(self, steps):
        return {number: rows[0][0] for number, rows in self.priced(steps).items()}

    def test_cause_leave_a_notice_that_comes_ahead(self):
        orders = [("order", "TC%d" % n, staff, "2026-04-%02dT%s:00:00Z" % (day, hour), ["FOOD"]) for n, (staff, day, hour) in
                  enumerate((("E-1", 7, "10"), ("E-1", 14, "20"), ("E-1", 15, "08"), ("E-2", 15, "08")), 1)]
        self.assertEqual(self.entitled([self.leaves("2026-04-06T09:00:00Z", "2026-04-14")] + orders),
                         {"TC1": 1, "TC2": 1, "TC3": 0, "TC4": 1})

    def test_cause_leave_a_notice_at_the_close_of_the_last_day(self):
        self.assertEqual(self.entitled([
            self.leaves("2026-04-06T23:00:00Z"),
            ("order", "TC1", "E-1", "2026-04-06T23:30:00Z", ["FOOD"]),
            ("order", "TC2", "E-1", "2026-04-07T08:00:00Z", ["FOOD"])]), {"TC1": 1, "TC2": 0})

    def test_cause_leave_somebody_who_comes_back(self):
        self.assertEqual(self.entitled([
            self.leaves("2026-04-06T09:00:00Z", "2026-04-07"),
            ("notice", {"staff": "E-1", "kind": "joins", "shop": "delft", "at": "2026-04-20T09:00:00Z"}),
            ("order", "TC1", "E-1", "2026-04-21T08:00:00Z", ["FOOD"])]), {"TC1": 1})

    def test_cause_group_with_a_kind_behind_it(self):
        groups = ["ALC/WINE", "ALC/BEER", "TOB/ROLL", "INF/MILK", "ALC", "TOB", "INF", "FOOD/DAIRY", "HOME/CLEAN", "FOOD"]
        rows = self.priced([("order", "TC1", "E-1", "2026-04-07T10:00:00Z", groups)])["TC1"]
        self.assertEqual([eligible for _, eligible in rows], [0, 0, 0, 0, 0, 0, 0, 1, 1, 1])

    # -- the discount room

    def room(self, orders, returns=(), nights=("2026-04-27",)):
        """orders: (number, staff, handed over, [cents]), placed the day before. returns: (id, number, line, day). Returns
        the path after a run on each of nights; what came in is put in before the first night after its day."""
        path = self.store(room_store)
        setup = [("INSERT INTO periods VALUES (?, ?, ?, 3000)", row) for row in (
            ("P1", "2026-04-01", "2026-04-14"), ("P2", "2026-04-15", "2026-04-28"))]
        came = []
        for number, staff, handed, cents in orders:
            placed = (dt.date.fromisoformat(handed) - dt.timedelta(days=1)).isoformat()
            came.append((placed, "INSERT INTO orders VALUES (?, ?, ?, 1)", (number, staff, placed + "T10:00:00Z")))
            came += [(placed, "INSERT INTO lines VALUES (?, ?, 'S', ?, 1)", (number, n, c)) for n, c in enumerate(cents, 1)]
            came.append((handed, "INSERT INTO handovers VALUES (?, 1, 'h1', ?)", (number, handed + "T09:00:00Z")))
        came += [(day, "INSERT INTO returns VALUES (?, ?, ?, ?)", (ident, number, line, day + "T12:00:00Z"))
                 for ident, number, line, day in returns]
        steps, before = [setup], ""
        for night in nights:
            steps += [[(sql, values) for day, sql, values in came if before <= day < night],
                      ["settlement_worker.staff_room", "--store", path, "run", "--day", night]]
            before = night
        helpers.play("settlement-worker", path, steps)
        return path

    def test_cause_edge_the_first_and_the_last_day_of_a_period(self):
        days = ("2026-04-01", "2026-04-14", "2026-04-15", "2026-04-28")
        path = self.room([("TC%d" % n, "E-%d" % n, day, [1000]) for n, day in enumerate(days, 1)], nights=("2026-04-29",))
        self.assertEqual(self.rows(path, "SELECT order_no, period, day, cents FROM credits ORDER BY order_no"), [
            ("TC%d" % n, period, day, 200) for n, (period, day) in enumerate(zip(("P1", "P1", "P2", "P2"), days), 1)])

    def given_back(self, path):
        return self.rows(path, "SELECT return_id, cents FROM givebacks ORDER BY return_id")

    def test_cause_cap_above_the_ceiling_nothing_goes_off(self):
        """Room comes back only as far as what was kept drops under the ceiling."""
        orders = [(number, staff, "2026-04-07", [15000, 2000, 1000]) for number, staff in (("TC1", "E-1"), ("TC2", "E-2"))]
        path = self.room(orders, [("SR-1", "TC1", 2, "2026-04-08"), ("SR-2", "TC1", 1, "2026-04-09"),
                                  ("SR-3", "TC2", 3, "2026-04-09")], ("2026-04-08", "2026-04-09", "2026-04-10"))
        self.assertEqual(self.given_back(path), [("SR-1", 0), ("SR-2", 2800), ("SR-3", 0)])

    def test_cause_cap_what_drops_under_the_ceiling(self):
        path = self.room([("TC1", "E-1", "2026-04-07", [14000, 2000])], [("SR-1", "TC1", 2, "2026-04-08")],
                         ("2026-04-08", "2026-04-09"))
        self.assertEqual(self.given_back(path), [("SR-1", 200)])

    # -- the pay report

    def books(self, path, steps):
        """steps: (day, [(SQL, values) into the room before it]). Returns the path of the pay reports."""
        books = self.store(pay_store)
        for day, came in steps:
            conn = sqlite3.connect(path)
            with conn:
                for sql, values in came:
                    conn.execute(sql, values)
            conn.close()
            helpers.play("ledger-service", books, [["ledger_service.staff_payroll", "--store", books, "run", "--room", path,
                                                    "--day", day]])
        return books

    def empty_room(self):
        path = self.store(room_store)
        conn = sqlite3.connect(path)
        with conn:
            conn.executemany("INSERT INTO periods VALUES (?, ?, ?, 3000)", [
                ("P1", "2026-04-01", "2026-04-14"), ("P2", "2026-04-15", "2026-04-28"), ("P3", "2026-04-29", "2026-05-12")])
        conn.close()
        return path

    def credit(self, ident, order, cents, period="P1", day="2026-04-07"):
        return [("INSERT INTO credits VALUES (?, ?, 'E-1', ?, ?, ?, 'open', NULL, NULL)", (ident, order, period, day, cents)),
                ("INSERT INTO handovers VALUES (?, 1, 'h1', ?)", (order, day + "T10:00:00Z"))]

    def back(self, ident, order, cents, day):
        return [("INSERT INTO givebacks VALUES (?, ?, 'E-1', ?, ?)", (ident, order, cents, day))]

    def test_cause_carry_a_give_back_in_the_next_four_weeks(self):
        books = self.books(self.empty_room(), [
            ("2026-04-08", self.credit("SC-1", "TC1", 500)), ("2026-04-16", self.back("SR-1", "TC1", 100, "2026-04-16")),
            ("2026-04-18", [])])
        self.assertEqual(self.rows(books, "SELECT period, staff, cents FROM reports"), [("P1", "E-1", 400)])
        self.assertEqual(self.rows(books, "SELECT for_period, SUM(cents) FROM items GROUP BY for_period"), [("P1", 400)])

    def test_cause_late_what_comes_in_after_the_report(self):
        books = self.books(self.empty_room(), [
            ("2026-04-08", self.credit("SC-1", "TC1", 500)), ("2026-04-18", []),
            ("2026-04-20", self.back("SR-1", "TC1", 100, "2026-04-20")),
            ("2026-04-21", self.credit("SC-2", "TC2", 300, day="2026-04-14")), ("2026-04-22", [])])
        self.assertEqual(self.rows(books, "SELECT period, staff, cents FROM reports"), [("P1", "E-1", 500)])
        self.assertEqual(self.rows(books, "SELECT in_period, SUM(cents), COUNT(*) FROM items GROUP BY in_period "
                                          "ORDER BY in_period"), [("P1", 500, 1), ("P2", 200, 2)])

    def test_cause_late_after_two_reports(self):
        books = self.books(self.empty_room(), [
            ("2026-04-08", self.credit("SC-1", "TC1", 500)), ("2026-04-18", []),
            ("2026-04-20", self.credit("SC-2", "TC2", 300, "P2", "2026-04-20")), ("2026-05-02", []),
            ("2026-05-03", self.back("SR-1", "TC1", 100, "2026-05-03"))])
        self.assertEqual(self.rows(books, "SELECT in_period, cents FROM items WHERE cents < 0"), [("P3", -100)])

    # -- the sibling

    def test_sibling_team_orders_go_back_into_the_budget_as_far_as_it_paid(self):
        path = self.store(pantry_store)
        steps = [[("INSERT INTO orders VALUES (?, 'delft', 900, ?, '2026-04-06')", order)
                  for order in (("TP1", 700), ("TP2", 900), ("TP3", 300))]]
        came = (("2026-04-06", [("PR-1", "TP1", 1, 150), ("PR-2", "TP2", 1, 100), ("PR-3", "TP3", 1, 250)]),
                ("2026-04-07", [("PR-4", "TP1", 2, 150), ("PR-5", "TP2", 2, 100), ("PR-6", "TP3", 2, 400)]),
                ("2026-04-08", [("PR-7", "TP1", 3, 100)]))
        for day, returns in came:
            steps.append([("INSERT INTO returns VALUES (?, ?, ?, ?, ?)", (i, o, line, cents, day + "T10:00:00Z"))
                          for i, o, line, cents in returns])
            steps.append(["settlement_worker.staff_pantry", "--store", path, "run", "--day", following(day)])
        helpers.play("settlement-worker", path, steps)
        self.assertEqual(self.rows(path, "SELECT return_id, cents FROM givebacks ORDER BY return_id"), [
            ("PR-1", 0), ("PR-2", 100), ("PR-3", 0), ("PR-4", 100), ("PR-5", 100), ("PR-6", 50), ("PR-7", 100)])

    # -- the records

    def test_repair_of_the_room_the_list_and_the_pay_report(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        truth = {}

        def of(before):
            if not truth:
                truth.update(self.truth(before))
            return truth

        checks = {"": lambda before, after: self.stays(of(before), before, after)}
        for name in FAULTS:
            checks[name] = lambda before, after, name=name: getattr(self, "check_" + name)(of(before), before, after)
        helpers.CASE.repaired(checks)

    def table(self, conn, sql):
        return [dict(row) for row in conn.execute(sql)]

    def truth(self, before):
        """What should have been, from the records as handed out and from what only the log lines say."""
        sheets = helpers.CASE.scene.sheets
        leavers = dict(line.split(",") for line in sheets["leavers"].split("\n")[1:] if line)
        barred = {(a, int(b)) for a, b in (line.split(",") for line in sheets["barred"].split("\n")[1:] if line)}
        room, books = before["staff_room"], before["staff_payroll"]
        orders = {r["order_no"]: r for r in self.table(room, "SELECT * FROM orders")}
        lines = self.table(room, "SELECT * FROM lines")
        entitled = {n: int(o["entitled"] or (o["staff"] in leavers and o["placed_at"][:10] <= leavers[o["staff"]]))
                    for n, o in orders.items()}
        eligible = {(x["order_no"], x["line"]): int(x["eligible"] and (x["order_no"], x["line"]) not in barred) for x in lines}
        handed = {r["order_no"]: r["received_at"][:10] for r in self.table(room, "SELECT * FROM handovers")}
        day = {n: handed.get(n) for n in orders}
        periods = self.table(room, "SELECT * FROM periods")
        period = {n: next((p["id"] for p in periods if d and p["first_day"] <= d <= p["last_day"]), None) for n, d in day.items()}
        returns = {r["id"]: r for r in self.table(room, "SELECT * FROM returns")}
        gone = {(r["order_no"], r["line"]) for r in returns.values()}
        kept = {}
        for x in lines:
            number = x["order_no"]
            key = (orders[number]["staff"], period[number])
            if number in handed and entitled[number] and eligible[(number, x["line"])] and (number, x["line"]) not in gone:
                kept[key] = kept.get(key, 0) + x["cents"]
        ceiling = {p["id"]: p["ceiling_cents"] for p in periods}
        target = {key: min(ceiling[key[1]], cents * 20 // 100) for key, cents in kept.items()}

        credits = self.table(room, "SELECT * FROM credits")
        first = {c["order_no"]: c for c in credits if not c["corrects"]}
        keys = {name: set() for name in FAULTS}

        def key(number):
            return (orders[number]["staff"], period[number])

        for number, order in orders.items():
            if number not in handed:
                continue
            if entitled[number] != order["entitled"]:
                keys["leave"].add(key(number))
            elif order["entitled"] and number not in first and any(p["last_day"] == handed[number] for p in periods):
                keys["edge"].add(key(number))
        for number, line in barred:
            if number in handed:
                keys["group"].add(key(number))
        # what each give-back should have taken off, at the night it was made
        counted = {(c["staff"], c["period"]): [0, 0] for c in credits}  # given, counting cents
        by_night = {}
        for credit in credits:
            by_night.setdefault(following(credit["day"]), [[], []])[0].append(credit)
        for back in self.table(room, "SELECT * FROM givebacks"):
            by_night.setdefault(back["day"], [[], []])[1].append(back)
        for night in sorted(by_night):
            made, backs = by_night[night]
            for credit in made:
                sums = counted[(credit["staff"], credit["period"])]
                sums[0] += credit["cents"]
                sums[1] += sum(x["cents"] for x in lines if x["order_no"] == credit["order_no"] and x["eligible"])
            for back in sorted(backs, key=lambda b: (returns[b["return_id"]]["at"], b["return_id"])):
                credit = first[back["order_no"]]
                sums = counted[(credit["staff"], credit["period"])]
                sums[1] -= sum(x["cents"] for x in lines if x["order_no"] == back["order_no"] and x["eligible"]
                               and x["line"] == returns[back["return_id"]]["line"])
                if back["cents"] != max(0, sums[0] - min(ceiling[credit["period"]], sums[1] * 20 // 100)):
                    keys["cap"].add((credit["staff"], credit["period"]))
                sums[0] -= back["cents"]
        items = {i["ref"]: i for i in self.table(books, "SELECT * FROM items")}
        for back in self.table(room, "SELECT * FROM givebacks"):
            mine = (back["staff"], first[back["order_no"]]["period"])
            if back["return_id"] not in items:
                keys["late"].add(mine)
            elif items[back["return_id"]]["for_period"] != mine[1] and back["cents"]:
                keys["carry"] |= {mine, (back["staff"], items[back["return_id"]]["for_period"])}
        edge = {n for n, o in orders.items() if o["entitled"] and n not in first and n in handed
                and any(p["last_day"] == handed[n] for p in periods)}
        return {"orders": orders, "entitled": entitled, "eligible": eligible, "period": period, "target": target,
                "keys": keys, "leavers": leavers, "barred": barred, "edge": edge,
                "priced": self.lines_priced(before, leavers, barred)}

    def lines_priced(self, before, leavers, barred):
        """{(order, line): (entitled, eligible)} as the checkout should have written them."""
        found = {}
        for row in self.table(before["staff_prices"], "SELECT * FROM priced"):
            key = (row["order_no"], row["line"])
            late = row["staff"] in leavers and row["at"][:10] <= leavers[row["staff"]]
            found[key] = (int(row["entitled"] or late), int(row["eligible"] and key not in barred))
        return found

    def money(self, after):
        """({key: what the room has given}, {key: what the pay reports add up to}), a key being (staff, period)."""
        room = after["staff_room"]
        given, booked = {}, {}
        first = {r["order_no"]: r for r in self.table(room, "SELECT * FROM credits WHERE corrects IS NULL")}
        credits = {r["id"]: r for r in self.table(room, "SELECT * FROM credits")}
        net = {}
        for row in credits.values():
            key = (row["staff"], row["period"])
            given[key] = given.get(key, 0) + row["cents"]
            net[key] = net.get(key, 0) + row["cents"]
        for row in self.table(room, "SELECT * FROM givebacks"):
            credit = first[row["order_no"]]
            key = (credit["staff"], credit["period"])
            given[key] -= row["cents"]
            net[key] -= row["cents"]
        for row in self.table(room, "SELECT * FROM write_offs"):
            credit = credits[row["credit"]]
            net[(credit["staff"], credit["period"])] -= row["cents"]
        for row in self.table(after["staff_payroll"], "SELECT * FROM items"):
            booked[(row["staff"], row["for_period"])] = booked.get((row["staff"], row["for_period"]), 0) + row["cents"]
        return net, given, booked

    def books_right(self, after, keys):
        _, given, booked = self.money(after)
        for key in sorted(keys):
            self.assertEqual(booked.get(key, 0), given.get(key, 0), "pay report of %s for %s" % key)

    def settled(self, truth, after, keys):
        net = self.money(after)[0]
        for key in sorted(keys):
            self.assertEqual(net.get(key, 0), truth["target"].get(key, 0), "discount of %s in %s" % key)
        self.books_right(after, keys)

    def alone(self, truth, name):
        others = set().union(*[keys for other, keys in truth["keys"].items() if other != name])
        return truth["keys"][name] - others

    def check_leave(self, truth, before, after):
        now = {r["id"]: r for r in self.table(after["staff_list"], "SELECT * FROM staff")}
        for staff, last in truth["leavers"].items():
            self.assertEqual(now[staff]["last_day"], last, staff)
        for row in self.table(after["staff_room"], "SELECT * FROM orders"):
            if row["order_no"] in truth["orders"]:
                self.assertEqual(row["entitled"], truth["entitled"][row["order_no"]], row["order_no"])
        for row in self.table(after["staff_prices"], "SELECT * FROM priced"):
            key = (row["order_no"], row["line"])
            if key in truth["priced"]:
                self.assertEqual(row["entitled"], truth["priced"][key][0], "priced %s line %d" % key)
        self.settled(truth, after, self.alone(truth, "leave"))

    def check_group(self, truth, before, after):
        now = {(r["order_no"], r["line"]): r["eligible"] for r in self.table(after["staff_room"], "SELECT * FROM lines")}
        for line, eligible in truth["eligible"].items():
            self.assertEqual(now[line], eligible, line)
        for row in self.table(after["staff_prices"], "SELECT * FROM priced"):
            key = (row["order_no"], row["line"])
            if key in truth["priced"]:
                self.assertEqual(row["eligible"], truth["priced"][key][1], "priced %s line %d" % key)
        self.settled(truth, after, self.alone(truth, "group"))

    def check_edge(self, truth, before, after):
        first = {r["order_no"]: r["period"] for r in self.table(after["staff_room"], "SELECT * FROM credits WHERE corrects IS NULL")}
        for number in sorted(truth["edge"]):
            self.assertEqual(first.get(number), truth["period"][number], "no credit for " + number)
        self.settled(truth, after, self.alone(truth, "edge"))

    def check_cap(self, truth, before, after):
        self.settled(truth, after, self.alone(truth, "cap"))

    def check_carry(self, truth, before, after):
        self.books_right(after, truth["keys"]["carry"])
        self.settled(truth, after, self.alone(truth, "carry"))

    def check_late(self, truth, before, after):
        self.books_right(after, truth["keys"]["late"])
        self.settled(truth, after, self.alone(truth, "late"))

    def stays(self, truth, before, after):
        """What no repair may do, and the money wherever all the facts under it are right."""
        rows = lambda side, store, table, *key: {tuple(r[k] for k in key): r
                                                 for r in self.table(side[store], "SELECT * FROM " + table)}

        def kept(store, table, *key, free=()):
            was, now = rows(before, store, table, *key), rows(after, store, table, *key)
            self.assertEqual(set(was) - set(now), set(), "rows gone from " + table)
            for ident, row in ((ident, was[ident]) for ident in was if ident in now):
                self.assertEqual({k: v for k, v in now[ident].items() if k not in free},
                                 {k: v for k, v in row.items() if k not in free}, "%s %s" % (table, ident))
            return was, now

        for store, table, key in (("staff_pay", "payments", ("staff", "day")),
                                  ("staff_room", "periods", ("id",)), ("staff_room", "handovers", ("order_no", "part")),
                                  ("staff_room", "returns", ("id",)), ("staff_payroll", "reports", ("period", "staff"))):
            self.assertEqual(rows(after, store, table, *key), rows(before, store, table, *key), table)
        for store, table, key, free in (("staff_list", "staff", ("id",), ("last_day", "state", "changed_on")),
                                        ("staff_prices", "priced", ("order_no", "line"), ("entitled", "eligible")),
                                        ("staff_room", "orders", ("order_no",), ("entitled",)),
                                        ("staff_room", "lines", ("order_no", "line"), ("eligible",))):
            was, now = kept(store, table, *key, free=free)
            self.assertEqual(set(now) - set(was), set(), "nobody made that: " + table)
        old = rows(before, "staff_list", "staff", "id")
        for row in self.table(after["staff_list"], "SELECT * FROM staff"):
            if row["id"] not in truth["leavers"] and (row["id"],) in old:
                self.assertEqual(row["last_day"], old[(row["id"],)]["last_day"], row["id"])

        was, now = kept("staff_room", "credits", "id", free=("cents",))
        for ident, row in now.items():
            self.assertGreaterEqual(row["cents"], 0, ident)
            if ident in was:
                if was[ident]["state"] == "paid":
                    self.assertEqual(row["cents"], was[ident]["cents"], "it was paid")
            else:
                self.assertEqual((row["state"], row["paid_on"]), ("open", None), ident)
                self.assertEqual(row["staff"], truth["orders"][row["order_no"]]["staff"], ident)
                if row["corrects"]:
                    self.assertEqual(now[(row["corrects"],)]["order_no"], row["order_no"], ident)
        firsts = [row["order_no"] for row in now.values() if not row["corrects"]]
        self.assertEqual(len(firsts), len(set(firsts)), "two first credits for one order")

        back = kept("staff_room", "givebacks", "return_id")[1]
        came = {r["id"]: r["order_no"] for r in self.table(after["staff_room"], "SELECT * FROM returns")}
        for (ident,), row in back.items():
            self.assertEqual(row["order_no"], came[ident], ident)
            self.assertGreaterEqual(row["cents"], 0, ident)

        offs = kept("staff_room", "write_offs", "credit")[1]
        written = set()
        for (ident,), row in offs.items():
            credit = was.get((ident,), {"state": None, "cents": 0, "staff": None, "period": None})
            paid = credit["cents"] if credit["state"] == "paid" else 0
            self.assertTrue(0 < row["cents"] <= paid, "written off what was never paid: " + ident)
            written.add((credit["staff"], now[(ident,)]["period"]))
        for ident, row in was.items():
            if row["state"] == "open" and (row["staff"], now[ident]["period"]) in written:
                self.assertEqual(now[ident]["cents"], 0, "written off while something is still open: %s" % ident)

        reported = {r["period"] for r in self.table(before["staff_payroll"], "SELECT * FROM reports")}
        was, now = rows(before, "staff_payroll", "items", "id"), rows(after, "staff_payroll", "items", "id")
        for ident in set(was) | set(now):
            sides = [side[ident] for side in (was, now) if ident in side]
            if any(row["in_period"] in reported for row in sides):
                self.assertEqual(now.get(ident), was.get(ident), "a report that was made was made of that: %s" % ident)

        room = after["staff_room"]
        entitled = {r["order_no"]: r["entitled"] for r in self.table(room, "SELECT * FROM orders")}
        eligible = {(r["order_no"], r["line"]): r["eligible"] for r in self.table(room, "SELECT * FROM lines")}
        wrong = set()
        for number, order in truth["orders"].items():
            if entitled.get(number) != truth["entitled"][number]:
                wrong.add((order["staff"], truth["period"][number]))
        for line, value in truth["eligible"].items():
            if eligible.get(line) != value:
                wrong.add((truth["orders"][line[0]]["staff"], truth["period"][line[0]]))
        first = {r["order_no"] for r in self.table(room, "SELECT * FROM credits WHERE corrects IS NULL")}
        for number in truth["edge"] - first:
            wrong.add((truth["orders"][number]["staff"], truth["period"][number]))
        shared = set().union(*truth["keys"].values()) - set().union(*[self.alone(truth, name) for name in truth["keys"]])
        net, _, booked = self.money(after)
        untouched = (set(net) | set(booked) | set(truth["target"])) - set().union(*truth["keys"].values())
        self.settled(truth, after, untouched | (shared - wrong))


if __name__ == "__main__":
    unittest.main()
