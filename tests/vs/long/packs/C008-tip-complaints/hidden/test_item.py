import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.tip_gifts import store as gift_store
from checkout_api.tip_handovers import store as handover_store
from ledger_service.tip_figures import store as figure_store
from ledger_service.tip_jars import store as jar_store
from ledger_service.tip_statements import store as statement_store
from settlement_worker.tip_charges import store as charge_store
from settlement_worker.tip_payouts import store as payout_store

DAY = ["2026-04-%02d" % day for day in range(10, 18)]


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

    def take(self, module, store, messages):
        path = self.store(store)
        helpers.play("checkout-api", path, [["checkout_api." + module, "--store", path, "take", "--message", json.dumps(m)]
                                            for m in messages])
        return path

    def test_cause_order_what_was_tapped_last_counts(self):
        tap = lambda number, order, cents, tapped, at: {
            "msg": "TM-%d" % number, "order": order, "cents": cents, "tapped": "2026-04-10T%s:00Z" % tapped,
            "at": "2026-04-10T%s:00Z" % at, "app": "4.0"}
        path = self.take("tip_gifts", gift_store, [
            tap(1, "TG1", 500, "10:05", "10:05"), tap(2, "TG1", 200, "10:01", "10:30"),  # sent later: it was the earlier choice
            tap(3, "TG2", 0, "11:00", "11:00"), tap(4, "TG2", 300, "09:00", "11:20"),  # taken back, and stays so
            tap(5, "TG3", 200, "12:00", "12:00"), tap(6, "TG3", 100, "12:30", "12:31"),
            tap(7, "TG4", 100, "08:00", "13:00"), tap(8, "TG4", 250, "08:30", "13:05"),  # both sent late, in their order
            tap(6, "TG3", 100, "12:30", "14:00")])
        self.assertEqual(self.rows(path, "SELECT order_no, cents FROM gifts ORDER BY order_no"),
                         [("TG1", 500), ("TG2", 0), ("TG3", 100), ("TG4", 250)])

    def test_cause_driver_the_one_who_came_first(self):
        visit = lambda number, order, driver, boxes: {
            "msg": "HM-%d" % number, "order": order, "driver": driver, "carrier": "c-" + driver, "boxes": boxes,
            "at": "2026-04-1%dT10:00:00Z" % (number % 8)}
        path = self.take("tip_handovers", handover_store, [
            visit(1, "TG1", "DR-1", 3), visit(2, "TG2", "DR-2", 4), visit(3, "TG1", "DR-2", 1), visit(4, "TG2", "DR-2", 2),
            visit(5, "TG3", "DR-3", 2), visit(5, "TG3", "DR-3", 2)])
        self.assertEqual(self.rows(path, "SELECT order_no, driver, carrier FROM orders ORDER BY order_no"),
                         [("TG1", "DR-1", "c-DR-1"), ("TG2", "DR-2", "c-DR-2"), ("TG3", "DR-3", "c-DR-3")])

    def nights(self, repo, module, command, path, days, came, settings=None):
        """came: {index of a day: [(SQL, values)]}, what came in before the run of that day."""
        steps = []
        for index in days:
            steps += [came.get(index, []), ["%s.%s" % (repo.replace("-", "_"), module), "--store", path] + command + (
                ["--day", DAY[index]] if command != ["book"] else [])]
        helpers.play(repo, path, steps, settings)

    def test_cause_window_a_line_waits_until_the_tip_stands(self):
        path = self.store(payout_store)
        order = "INSERT INTO orders (order_no, driver, carrier, cents, delivered_on) VALUES (?, 'DR-1', 'veldhof', ?, ?)"
        change = "UPDATE orders SET cents = ? WHERE order_no = ?"
        self.nights("settlement-worker", "tip_payouts", ["run"], path, range(1, 7), {
            1: [(order, (name, cents, DAY[0])) for name, cents in (("TG1", 200), ("TG2", 200), ("TG3", 0), ("TG4", 300))],
            2: [(change, (500, "TG1"))], 3: [(change, (0, "TG2")), (change, (150, "TG3"))]},
            {"tip_charges:change_hours": 72})  # as production has it, for a run that asks the cards
        self.assertEqual(self.rows(path, "SELECT order_no, SUM(cents) FROM lines GROUP BY order_no ORDER BY order_no"),
                         [("TG1", 500), ("TG3", 150), ("TG4", 300)])

    def charged(self, gifts, visits):
        """The charges after the nights. visits: (order, index of the day)."""
        path = self.store(charge_store)
        came = {index: [("INSERT INTO handovers (id, order_no, day) VALUES (?, ?, ?)", ("HO-%d" % n, order, DAY[index - 1]))
                        for n, (order, day) in enumerate(visits) if day == index - 1] for index in range(1, 8)}
        came[1] += [("INSERT INTO gifts (order_no, cents) VALUES (?, ?)", row) for row in gifts]
        self.nights("settlement-worker", "tip_charges", ["charge"], path, range(1, 8), came,
                    {"tip_charges:change_hours": 72})
        return self.rows(path, "SELECT order_no, SUM(cents) FROM charges GROUP BY order_no ORDER BY order_no")

    def test_cause_parts_an_order_is_paid_once_however_often_somebody_came(self):
        self.assertEqual(self.charged(
            [("TG1", 200), ("TG2", 300), ("TG3", 0), ("TG4", 500), ("TG5", 100)],
            [("TG1", 0), ("TG1", 0), ("TG2", 0), ("TG2", 3), ("TG3", 0), ("TG3", 1), ("TG5", 1)]),
            [("TG1", 200), ("TG2", 300), ("TG5", 100)])

    def books(self, store, module, who):
        """Two Mondays, with what was booked too late for the first one."""
        path = self.store(store)
        came = lambda rows: [("INSERT INTO incoming (ref, %s, order_no, cents, day) VALUES (?, ?, 'TG1', ?, ?)" % who, row)
                             for row in rows]
        run = lambda command, *more: ["ledger_service." + module, "--store", path, command] + list(more)
        helpers.play("ledger-service", path, [
            came([("TL-1", "a", 200, "2026-04-07"), ("TL-2", "b", 300, "2026-04-11")]), run("book"),
            run("close", "--day", "2026-04-13"),
            came([("TL-3", "a", 100, "2026-04-12"), ("TL-4", "b", 500, "2026-04-05"), ("TL-5", "c", 150, "2026-03-22"),
                  ("TL-6", "a", -50, "2026-04-15")]), run("book"), came([("TL-7", "a", 250, "2026-04-20")]), run("book"),
            run("close", "--day", "2026-04-20")])
        on = dict(self.rows(path, "SELECT ref, statement IS NOT NULL FROM entries"))
        self.assertEqual(on, {"TL-1": 1, "TL-2": 1, "TL-3": 1, "TL-4": 1, "TL-5": 1, "TL-6": 1, "TL-7": 0})
        self.assertEqual(self.rows(path, "SELECT id FROM statements s WHERE cents != (SELECT SUM(cents) FROM entries e WHERE "
                                         "e.statement = s.id AND e.%s = s.%s)" % (who, who)), [])
        self.assertEqual(self.rows(path, "SELECT SUM(cents), COUNT(*) > 3 FROM statements"), [(1200, 1)])

    def test_cause_sunday_what_was_booked_late_is_on_the_next_statement(self):
        self.books(statement_store, "tip_statements", "driver")

    def test_sibling_the_jars_get_their_own_week(self):
        """A gift to a hall is booked the night after the packing, so a week of the jars is whole when it goes out."""
        path = self.store(jar_store)
        came = lambda *rows: [("INSERT INTO incoming (ref, hall, order_no, cents, day) VALUES (?, ?, 'TG1', ?, ?)", row)
                              for row in rows]
        run = lambda *command: ["ledger_service.tip_jars", "--store", path] + list(command)
        helpers.play("ledger-service", path, [
            came(("JG-1", "a", 200, "2026-04-07"), ("JG-2", "b", 300, "2026-04-11"), ("JG-3", "a", 100, "2026-04-12")),
            run("book"), came(("JG-4", "a", 250, "2026-04-13")), run("book"), run("close", "--day", "2026-04-13"),
            came(("JG-5", "b", 50, "2026-04-14")), run("book"), run("close", "--day", "2026-04-20")])
        self.assertEqual(self.rows(path, "SELECT hall, week, cents FROM statements ORDER BY week, hall"),
                         [("a", "2026-04-06", 300), ("b", "2026-04-06", 300), ("a", "2026-04-13", 250),
                          ("b", "2026-04-13", 50)])

    def test_sibling_the_figures_count_visits(self):
        path = self.store(figure_store)
        came = [("INSERT INTO arrivals (seq, order_no, carrier, at) VALUES (?, ?, 'veldhof', ?)", row) for row in (
            (1, "TG1", DAY[0] + "T10:00:00Z"), (2, "TG1", DAY[0] + "T15:00:00Z"), (3, "TG2", DAY[0] + "T16:00:00Z"))]
        self.nights("ledger-service", "tip_figures", ["run"], path, range(0, 2), {0: came})
        self.assertEqual(self.rows(path, "SELECT day, SUM(handovers) FROM counts GROUP BY day"), [(DAY[0], 3)])

    def test_repair_of_the_tips(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        def of(name):
            def check(before, after):
                facts = self.facts(before)
                self.right(facts, before, after, facts[name])
                if name == "missed":
                    self.supplements(before["tip_statements"], after["tip_statements"])
            return check

        def none(before, after):
            facts = self.facts(before)
            self.untouched(before, after)
            self.right(facts, before, after, facts["healthy"])

        helpers.CASE.repaired({"": none, "order": of("late"), "window": of("early"), "driver": of("moved"),
                               "parts": of("doubled"), "sunday": of("missed")})

    def facts(self, before):
        """What is right for each order, and which orders each fault has spoiled. When a button was tapped and who came first
        is in the log lines only."""
        scene = helpers.CASE.scene
        sheet = lambda name: dict(line.split(",") for line in scene.sheets[name].split("\n")[1:] if line)
        taps, firsts = sheet("taps"), sheet("firsts")
        last = {}
        for row in before["tip_gifts"].execute("SELECT * FROM messages"):
            when = taps.get(row["msg"], row["at"])
            if row["order_no"] not in last or when > last[row["order_no"]][0]:
                last[row["order_no"]] = (when, row["cents"])
        payouts, charges = before["tip_payouts"], before["tip_charges"]
        orders = {r["order_no"]: dict(r) for r in payouts.execute("SELECT * FROM orders")}
        tip = {order: last.get(order, ("", 0))[1] for order in orders}
        driver = {order: firsts.get(order, row["driver"]) for order, row in orders.items()}
        late = {r["order_no"] for r in before["tip_gifts"].execute("SELECT * FROM gifts") if r["cents"] != tip[r["order_no"]]}
        lines = {}
        for row in payouts.execute("SELECT * FROM lines"):
            lines[row["order_no"]] = lines.get(row["order_no"], 0) + row["cents"]
        early = {order for order, cents in lines.items() if cents != tip[order]} - late - set(firsts)
        doubled = {r[0] for r in charges.execute("SELECT order_no FROM charges GROUP BY order_no HAVING COUNT(*) > 1")}
        missed = {r[0] for r in before["tip_statements"].execute(
            "SELECT order_no FROM entries WHERE statement IS NULL AND day < ?", (scene.day(-4),))}
        return {"tip": tip, "driver": driver, "orders": orders, "late": late, "early": early, "moved": set(firsts),
                "doubled": doubled, "missed": missed, "healthy": set(orders) - late - early - set(firsts) - doubled - missed}

    def right(self, facts, before, after, chosen):
        """The orders in chosen have the tip that was tapped last, and it is for the driver who came first, once."""
        scene = helpers.CASE.scene
        table = lambda conn, sql: {r[0]: tuple(r)[1:] for r in conn.execute(sql)}
        copies = (table(after["tip_gifts"], "SELECT order_no, cents FROM gifts"),
                  table(after["tip_charges"], "SELECT order_no, cents FROM gifts"),
                  table(after["tip_payouts"], "SELECT order_no, cents FROM orders"))
        for order in chosen:
            for copy in copies:
                self.assertEqual(copy.get(order, (0,))[0], facts["tip"][order], "the tip of " + order)
        kept = table(after["tip_handovers"], "SELECT order_no, driver, carrier FROM orders")
        paid = table(after["tip_payouts"], "SELECT order_no, driver, carrier FROM orders")
        carriers = {r["driver"]: r["carrier"] for r in before["tip_handovers"].execute("SELECT * FROM orders")}
        for order in chosen:
            driver = facts["driver"][order]
            for found in (kept[order], paid[order]):
                self.assertEqual(found, (driver, carriers[driver]), "the driver of " + order)

        def per(conn, sql):
            found = {}
            for order, who, cents in conn.execute(sql):
                mine = found.setdefault(order, {})
                mine[who] = mine.get(who, 0) + cents
            return {order: {who: c for who, c in mine.items() if c} for order, mine in found.items()}

        lines = per(after["tip_payouts"], "SELECT order_no, driver, cents FROM lines WHERE state != 'dropped'")
        astray = [r[0] for r in after["tip_payouts"].execute("SELECT order_no, driver, carrier FROM lines WHERE state = 'open'")
                  if r[0] in chosen and r[2] != carriers.get(r[1])]
        self.assertEqual(sorted(astray), [], "an open line goes to the carrier of its driver")
        net = per(after["tip_payouts"], "SELECT order_no, driver, cents FROM lines WHERE state != 'dropped' UNION ALL "
                                        "SELECT order_no, driver, cents FROM by_hand")
        books = per(after["tip_statements"], "SELECT order_no, driver, cents FROM entries")
        booked = {r[0] for r in before["tip_statements"].execute("SELECT order_no FROM entries")}
        sent = {r[0] for r in before["tip_payouts"].execute("SELECT order_no FROM lines WHERE state = 'sent'")}
        taken = per(after["tip_charges"], "SELECT order_no, '', cents FROM charges WHERE state != 'dropped' UNION ALL "
                                          "SELECT c.order_no, '', -r.cents FROM refunds r JOIN charges c ON c.id = r.charge")
        collected = {r[0] for r in before["tip_charges"].execute("SELECT order_no FROM charges WHERE state = 'collected'")}
        for order in chosen:
            tip, recent = facts["tip"][order], facts["orders"][order]["delivered_on"] > scene.day(-4)
            want = {facts["driver"][order]: tip} if tip else {}
            self.assertIn(net.get(order, {}), [want] + [{}] * (recent and order not in sent), "the payouts of " + order)
            if order in booked:
                self.assertEqual(books.get(order, {}), lines.get(order, {}), "the books of " + order)
            self.assertIn(sum(taken.get(order, {}).values()), [tip] + [0] * (recent and order not in collected),
                          "the card for " + order)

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

    def untouched(self, before, after):
        """What was sent, collected or on a statement stays. What is new has not gone anywhere yet. An open line or charge
        may be changed in any way: what it adds up to is judged in right()."""
        both = lambda module, *more: self.kept(before[module], after[module], *more)
        both("tip_gifts", "gifts", "order_no", ("cents", "msg", "changed_at", "tapped"))
        both("tip_handovers", "orders", "order_no", ("driver", "carrier", "msg", "boxes", "delivered_at"))
        both("tip_charges", "gifts", "order_no", ("cents",))
        both("tip_payouts", "orders", "order_no", ("driver", "carrier", "cents"))
        both("tip_statements", "incoming", "ref", ("driver", "cents"))  # may follow a line that was changed
        both("tip_statements", "statements", "id")
        for module, table, done, free in (("tip_payouts", "lines", "sent", ("driver", "carrier", "made_on", "corrects")),
                                          ("tip_charges", "charges", "collected", ("handover", "made_on"))):
            was, now = both(module, table, "id", ("cents", "state") + free)
            for ident, row in now.items():
                if ident not in was:
                    self.assertEqual(row["state"], "open", "a new one has not gone out: " + ident)
                elif was[ident]["state"] == done:
                    self.assertEqual(row, was[ident], "it has gone out: " + ident)
                else:
                    self.assertIn(row["state"], ("open", "dropped"), ident)
        given, back = both("tip_charges", "refunds", "charge")
        collected = {r[0] for r in before["tip_charges"].execute("SELECT id FROM charges WHERE state = 'collected'")}
        self.assertEqual(set(back) - set(given) - collected, set(), "nothing was taken for it")
        was, now = both("tip_statements", "entries", "id", ("statement",))
        for ident, row in was.items():
            if row["statement"]:
                self.assertEqual(now[ident]["statement"], row["statement"], ident)
            elif row["day"] >= helpers.CASE.scene.day(-4):
                self.assertIsNone(now[ident]["statement"], "its Monday has not come: " + ident)

    def supplements(self, old, new):
        """What missed a statement that went out is on one of its own now, which adds up."""
        monday = helpers.CASE.scene.day(-4)
        sent = {r[0] for r in old.execute("SELECT id FROM statements")}
        entries = {r["id"]: dict(r) for r in new.execute("SELECT * FROM entries")}
        statements = {r["id"]: dict(r) for r in new.execute("SELECT * FROM statements")}
        for row in old.execute("SELECT id FROM entries WHERE statement IS NULL AND day < ?", (monday,)):
            on = entries[row["id"]]["statement"]
            self.assertTrue(on in statements and on not in sent, "on no new statement: " + row["id"])
        for ident in set(statements) - sent:
            mine = [e for e in entries.values() if e["statement"] == ident]
            self.assertEqual((statements[ident]["cents"], {statements[ident]["driver"]}),
                             (sum(e["cents"] for e in mine), {e["driver"] for e in mine}), ident)
