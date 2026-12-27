import datetime as dt
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.pause_orders import store as order_store
from checkout_api.pause_requests import store as pause_store
from ledger_service.pause_books import store as book_store
from ledger_service.pause_carriers import store as carrier_store
from settlement_worker.pause_fees import store as fee_store
from settlement_worker.pause_hours import store as hour_store
from settlement_worker.pause_stock import store as stock_store

REPOS = {"pause_requests": "checkout-api", "pause_orders": "checkout-api", "pause_fees": "settlement-worker",
         "pause_hours": "settlement-worker", "pause_stock": "settlement-worker", "pause_books": "ledger-service",
         "pause_carriers": "ledger-service"}
STORES = {"pause_requests": pause_store, "pause_orders": order_store, "pause_fees": fee_store, "pause_hours": hour_store,
          "pause_stock": stock_store, "pause_books": book_store, "pause_carriers": carrier_store}
VOUCHER = 500


def april(day):
    """2026-04-06 is a Monday."""
    return "2026-04-%02d" % day


def later(day, days):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()


def weekday(day):
    return dt.date.fromisoformat(day).weekday()


def monday(day):
    return later(day, -weekday(day))


class Item(unittest.TestCase):
    """The jobs run as the night runs them, by their command. What a function in them is called or takes is up to whoever
    puts it right."""

    def store(self, module):
        """The path of an empty store."""
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        STORES[module].connect(path).close()
        return path

    def put(self, path, sql, *values):
        conn = sqlite3.connect(path)
        conn.execute(sql, values)
        conn.commit()
        conn.close()

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def job(self, module, path, day, **others):
        command = ["%s.%s" % (REPOS[module].replace("-", "_"), module), "--store", path, "run", "--day", day]
        for name, other in others.items():
            command += ["--" + name, other]
        helpers.play(REPOS[module], path, [command])

    # -- the pauses

    def ask(self, path, kind, pause, customer, from_day, until, app, at, by="app"):
        self.put(path, "INSERT INTO inbox (kind, pause, customer, from_day, until, by, app, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 kind, pause, customer, from_day, until, by, app, at + "T10:00:00Z")

    def test_cause_back_the_new_screen_sends_the_first_day_at_home(self):
        path = self.store("pause_requests")
        for n, (app, until, by) in enumerate((("3.0.0", april(20), "app"), ("3.0.2", april(20), "app"),
                                              ("3.1.0", april(20), "app"), ("2.8.1", april(19), "app"),
                                              ("2.6.4", april(19), "app"), ("-", april(19), "desk"))):
            self.ask(path, "pause", "PS-%d" % n, "C-%d" % n, april(13), until, app, april(9), by)
        self.ask(path, "pause", "PS-7", "C-7", april(15), april(16), "3.0.1", april(9))
        self.job("pause_requests", path, april(10))
        self.assertEqual(self.rows(path, "SELECT first_day, last_day, state FROM pauses WHERE id < 'PS-7' ORDER BY id"),
                         [(april(13), april(19), "on")] * 6)
        self.assertEqual(self.rows(path, "SELECT first_day, last_day, state FROM pauses WHERE id = 'PS-7'"),
                         [(april(15), april(15), "on")])

    def test_cause_back_coming_home_early_and_calling_off_stay_as_they_were(self):
        path = self.store("pause_requests")
        for n, (app, until) in enumerate((("3.0.1", april(27)), ("2.8.1", april(26)), ("3.0.1", april(27))), 1):
            self.ask(path, "pause", "PS-%d" % n, "C-%d" % n, april(13), until, app, april(6))
        self.job("pause_requests", path, april(7))
        self.ask(path, "end", "PS-1", "C-1", april(16), None, "3.0.1", april(14))
        self.ask(path, "end", "PS-2", "C-2", april(16), None, "3.0.1", april(14))
        self.ask(path, "cancel", "PS-3", "C-3", None, None, "3.0.1", april(8))
        self.job("pause_requests", path, april(15))
        self.assertEqual(self.rows(path, "SELECT last_day, state FROM pauses ORDER BY id")[:2], [(april(15), "on")] * 2)
        self.assertEqual(self.rows(path, "SELECT state FROM pauses ORDER BY id")[2], ("off",))

    # -- the orders

    def orders(self, customers):
        """customers: {name: (first, last) of a pause}, all with a delivery on Wednesday 15. Returns the two stores."""
        paths = self.store("pause_orders"), self.store("pause_requests")
        for name, span in customers.items():
            self.put(paths[0], "INSERT INTO standing VALUES (?, 'breda', 'tilburg', 2, 10)", name)
            if span:
                self.put(paths[1], "INSERT INTO pauses VALUES (?, ?, ?, ?, 'on', ?, ?)", "PS-" + name, name, span[0], span[1],
                         april(1), april(1))
        return paths

    def night(self, paths, day):
        self.job("pause_orders", paths[0], day, pauses=paths[1])

    def ordered(self, paths):
        return [name for name, in self.rows(paths[0], "SELECT customer FROM orders WHERE day = '%s' AND state != 'dropped' "
                                                      "ORDER BY customer" % april(15))]

    def test_cause_return_home_again_by_the_evening_before(self):
        paths = self.orders({"C-end": (april(14), april(20)), "C-off": (april(15), april(20)), "C-gone": (april(14), april(20)),
                             "C-home": None})
        self.night(paths, april(13))
        self.put(paths[1], "UPDATE pauses SET last_day = ? WHERE customer = 'C-end'", april(14))
        self.put(paths[1], "UPDATE pauses SET state = 'off' WHERE customer = 'C-off'")
        self.night(paths, april(14))
        self.assertEqual(self.ordered(paths), ["C-end", "C-home", "C-off"])

    def test_cause_return_an_order_that_was_dropped(self):
        """Paused after the order was made, and home again in time."""
        paths = self.orders({"C-1": None, "C-2": None})
        self.night(paths, april(8))
        self.night(paths, april(13))
        for name in ("C-1", "C-2"):
            self.put(paths[1], "INSERT INTO pauses VALUES (?, ?, ?, ?, 'on', ?, ?)", "PS-" + name, name, april(15), april(20),
                     april(13), april(13))
        self.night(paths, april(13))
        self.put(paths[1], "UPDATE pauses SET state = 'off' WHERE customer = 'C-1'")
        self.night(paths, april(14))
        self.assertEqual(self.ordered(paths), ["C-1"])
        self.assertEqual(len(self.rows(paths[0], "SELECT id FROM orders WHERE customer = 'C-1' AND day = '%s'" % april(15))), 1)

    # -- the fees

    def fees(self, weekdays, pauses):
        paths = self.store("pause_fees"), self.store("pause_requests"), self.store("pause_orders")
        for name, day in weekdays.items():
            self.put(paths[2], "INSERT INTO standing VALUES (?, 'breda', 'tilburg', ?, 10)", name, day)
        for n, (name, first, last, state) in enumerate(pauses):
            self.put(paths[1], "INSERT INTO pauses VALUES (?, ?, ?, ?, ?, ?, ?)", "PS-%d" % n, name, first, last, state,
                     april(1), april(1))
        return paths

    def charged(self, paths, day):
        self.job("pause_fees", paths[0], day, pauses=paths[1], standing=paths[2])
        return sorted(self.rows(paths[0], "SELECT customer, week FROM charges WHERE state != 'dropped' AND id NOT IN "
                                          "(SELECT charge FROM credits)"))

    def test_cause_week_the_day_the_delivery_would_come(self):
        paths = self.fees({"C-thu": 3, "C-tue": 1, "C-mon": 0, "C-off": 3},
                          [("C-thu", april(15), april(17), "on"), ("C-tue", april(13), april(13), "on"),
                           ("C-mon", april(13), april(14), "on"), ("C-off", april(13), april(19), "off")])
        found = self.charged(paths, april(11))
        self.assertEqual(found, [("C-off", april(13)), ("C-tue", april(13))])

    def test_cause_week_what_is_given_back(self):
        """An open charge is dropped and a collected one credited, by the same rule."""
        paths = self.fees({"C-1": 4, "C-2": 4, "C-3": 4}, [("C-1", april(17), april(18), "on"), ("C-2", april(16), april(17), "on"),
                                                           ("C-3", april(13), april(16), "on")])
        for n, (name, state) in enumerate((("C-1", "open"), ("C-2", "collected"), ("C-3", "collected")), 1):
            self.put(paths[0], "INSERT INTO charges VALUES (?, ?, ?, 150, ?, ?)", "KF-%d" % n, name, april(13), state, april(11))
        found = self.charged(paths, april(14))
        self.assertEqual(found, [("C-3", april(13))])
        self.assertEqual(self.rows(paths[0], "SELECT charge, cents FROM credits"), [("KF-2", 150)])

    # -- the kept hours

    def test_cause_other_a_day_that_another_pause_has(self):
        paths = self.store("pause_hours"), self.store("pause_requests"), self.store("pause_orders")
        names = ("C-1", "C-2", "C-3", "C-4")
        for name in names:
            self.put(paths[2], "INSERT INTO standing VALUES (?, 'breda', 'tilburg', 2, 10)", name)

        def pause(ident, name, first, last, state="on"):
            self.put(paths[1], "INSERT OR REPLACE INTO pauses VALUES (?, ?, ?, ?, ?, ?, ?)", ident, name, first, last, state,
                     april(1), april(1))

        def night(day):
            self.job("pause_hours", paths[0], day, pauses=paths[1], standing=paths[2])
            return {(name, on): state for name, on, state in self.rows(
                paths[0], "SELECT customer, day, state FROM kept WHERE day IN ('%s', '%s')" % (april(15), april(22)))}

        for name in names[:3]:
            pause("PS-a" + name, name, april(13), april(23))
        pause("PS-aC-4", "C-4", april(14), april(23))
        night(april(9))
        pause("PS-bC-1", "C-1", april(14), april(16))
        pause("PS-bC-2", "C-2", april(21), april(30))
        night(april(10))
        pause("PS-bC-1", "C-1", april(14), april(16), "off")  # called off
        pause("PS-bC-2", "C-2", april(21), april(21))  # home early
        pause("PS-aC-3", "C-3", april(13), april(14))  # home early, one pause only
        pause("PS-aC-4", "C-4", april(14), april(23), "off")  # called off, one pause only
        self.assertEqual(night(april(11)), {
            ("C-1", april(15)): "free", ("C-1", april(22)): "free", ("C-2", april(15)): "free", ("C-2", april(22)): "free",
            ("C-3", april(15)): "held", ("C-3", april(22)): "held",
            ("C-4", april(15)): "held", ("C-4", april(22)): "held"})

    # -- the held goods

    def test_cause_basket_what_is_in_it_now(self):
        paths = self.store("pause_stock"), self.store("pause_requests"), self.store("pause_orders")
        self.put(paths[2], "INSERT INTO standing VALUES ('C-1', 'breda', 'tilburg', 2, 10)")
        for sku, qty in (("apples", 1), ("bread", 2), ("eggs", 3)):
            self.put(paths[2], "INSERT INTO basket VALUES ('C-1', ?, ?)", sku, qty)
        self.put(paths[1], "INSERT INTO pauses VALUES ('PS-1', 'C-1', ?, ?, 'on', ?, ?)", april(8), april(16), april(6), april(6))

        def night(day):
            self.job("pause_stock", paths[0], day, pauses=paths[1], standing=paths[2])

        night(april(8))
        self.assertEqual(self.rows(paths[0], "SELECT * FROM holds"), [])
        self.put(paths[2], "UPDATE basket SET qty = 4 WHERE sku = 'apples'")
        self.put(paths[2], "DELETE FROM basket WHERE sku = 'eggs'")
        self.put(paths[2], "INSERT INTO basket VALUES ('C-1', 'milk', 1)")
        night(april(10))
        night(april(17))
        self.assertEqual(self.rows(paths[0], "SELECT sku, qty FROM holds WHERE day = '%s' ORDER BY sku" % april(22)),
                         [("apples", 4), ("bread", 2), ("milk", 1)])

    # -- the accounts

    def account(self, module):
        paths = self.store(module), self.store("pause_fees"), self.store("pause_orders")
        for name, hall in (("C-1", "tilburg"), ("C-2", "utrecht")):
            self.put(paths[2], "INSERT INTO standing VALUES (?, 'breda', ?, 2, 10)", name, hall)
        return paths

    def charge(self, paths, ident, name, week, state):
        self.put(paths[1], "INSERT INTO charges VALUES (?, ?, ?, 150, ?, ?)", ident, name, week, state, later(week, -2))

    def book(self, module, paths, day):
        self.job(module, paths[0], day, fees=paths[1], standing=paths[2])

    def test_cause_late_on_a_statement_that_still_goes_out(self):
        paths = self.account("pause_books")
        for week in ("2026-03-30", april(6)):
            self.put(paths[0], "INSERT INTO statements VALUES (?, 'breda', ?, 150, ?)", "PT-" + week, week, later(week, 7))
        self.charge(paths, "KF-1", "C-1", april(6), "dropped")
        self.charge(paths, "KF-2", "C-2", april(20), "open")  # charged in the weekend before its week
        self.book("pause_books", paths, april(18))
        found = self.rows(paths[0], "SELECT ref, kind, cents, day FROM entries ORDER BY ref, kind")
        self.assertEqual([row[:3] for row in found], [("KF-1", "back", -150), ("KF-1", "fee", 150), ("KF-2", "fee", 150)])
        for ref, kind, _, day in found:
            self.assertGreaterEqual(monday(day), april(13), (ref, kind, "that statement has gone"))
            self.assertLessEqual(monday(day), april(20), (ref, kind))
        # on a Monday the statement of the week before has not gone yet at 03:10
        self.charge(paths, "KF-3", "C-1", april(13), "dropped")
        self.book("pause_books", paths, april(20))
        for day, in self.rows(paths[0], "SELECT day FROM entries WHERE ref = 'KF-3'"):
            self.assertIn(monday(day), (april(13), april(20)))
        # and on the Tuesday it has
        self.put(paths[0], "INSERT INTO statements VALUES ('PT-13', 'breda', ?, 0, ?)", april(13), april(20))
        self.charge(paths, "KF-4", "C-2", april(13), "open")
        self.book("pause_books", paths, april(21))
        for day, in self.rows(paths[0], "SELECT day FROM entries WHERE ref = 'KF-4'"):
            self.assertGreaterEqual(monday(day), april(20), "that statement has gone")

    def test_sibling_an_invoice_that_has_gone(self):
        paths = self.account("pause_carriers")
        for carrier in ("brandts", "veldhof"):
            self.put(paths[0], "INSERT INTO invoices VALUES (?, ?, '2026-03', 40, ?)", "PI-" + carrier, carrier, april(1))
        self.charge(paths, "KF-1", "C-1", "2026-03-23", "dropped")
        self.charge(paths, "KF-2", "C-2", "2026-03-30", "open")
        self.charge(paths, "KF-3", "C-1", april(6), "open")
        self.book("pause_carriers", paths, april(2))
        found = self.rows(paths[0], "SELECT ref, kind, cents, day FROM entries ORDER BY ref, kind")
        self.assertEqual([row[:3] for row in found], [("KF-1", "back", -40), ("KF-1", "share", 40), ("KF-2", "share", 40),
                                                      ("KF-3", "share", 40)])
        for ref, kind, _, day in found:
            self.assertEqual(day[:7], "2026-04", (ref, kind, "that invoice has gone"))

    # -- the records

    def test_repair_of_what_the_faults_left(self):
        helpers.CASE.repaired({
            "": self.no_harm, "back": self.check_pauses, "return": self.check_vouchers, "week": self.check_fees,
            "other": self.check_hours, "basket": self.check_holds, "late": self.check_books})

    def table(self, conns, module, name, key):
        return {row[key]: dict(row) for row in conns[module].execute("SELECT * FROM " + name)}

    def kept(self, before, after, module, name, key, free=()):
        """The rows that were there are there, and nothing in them has changed but what is in free."""
        was, now = self.table(before, module, name, key), self.table(after, module, name, key)
        self.assertEqual(set(was) - set(now), set(), name)
        for ident, row in ((ident, was[ident]) for ident in sorted(set(was) & set(now))):
            self.assertEqual({k: now[ident][k] for k in row if k not in free}, {k: row[k] for k in row if k not in free}, ident)
        return was, now

    def sheet(self, name):
        return [line.split(",") for line in helpers.CASE.scene.sheets[name].split("\n")[1:] if line]

    def away(self):
        """Whether a customer is truly away on a day."""
        spans = {}
        for _, customer, first, last in self.sheet("truth"):
            spans.setdefault(customer, []).append((first, last))
        return lambda customer, day: any(first <= day <= last for first, last in spans.get(customer, ()))

    def delivery(self, before):
        """The day a customer's delivery had in a week, named by its Monday."""
        moved = {customer: (since, int(old)) for customer, since, old in self.sheet("days")}
        now = dict(tuple(r) for r in before["pause_orders"].execute("SELECT customer, weekday FROM standing"))
        return lambda customer, week: later(week, moved[customer][1] if customer in moved and week < moved[customer][0]
                                            else now[customer])

    def no_harm(self, before, after):
        today, away, delivery = helpers.CASE.scene.day(0), self.away(), self.delivery(before)
        was, now = self.kept(before, after, "pause_requests", "pauses", "id", ("last_day", "state", "changed"))
        self.assertEqual(set(now), set(was), "nobody asked for that pause")
        screen = dict(self.sheet("screen"))
        for ident in set(was) - set(screen):
            self.assertEqual((now[ident]["last_day"], now[ident]["state"]), (was[ident]["last_day"], was[ident]["state"]), ident)
        old, new = self.kept(before, after, "pause_orders", "orders", "id", ("state",))
        for ident, row in new.items():
            if ident not in old:
                self.assertGreater(row["day"], today, "we do not drive it later")
            elif old[ident]["day"] <= today and row["state"] != old[ident]["state"]:
                self.assertEqual((old[ident]["state"], row["state"]), ("made", "delivered"), ident)
        self.kept(before, after, "pause_orders", "vouchers", "id")
        had, charges = self.kept(before, after, "pause_fees", "charges", "id", ("state",))
        for ident, row in charges.items():
            if ident not in had:
                self.assertGreater(row["week"], today, "never after the fact")
                self.assertFalse(away(row["customer"], delivery(row["customer"], row["week"])), ident)
        _, credits = self.kept(before, after, "pause_fees", "credits", "charge")
        for ident, row in credits.items():
            self.assertEqual(row["cents"], charges[ident]["cents"], ident)
            self.assertNotEqual(charges[ident]["state"], "dropped", ident)
        hours, held = self.table(before, "pause_hours", "kept", "id"), self.table(after, "pause_hours", "kept", "id")
        for ident, row in hours.items():
            if row["day"] < today:
                self.assertEqual(held.get(ident), row, "that day is over")
        past = lambda conns: sorted(tuple(r) for r in conns["pause_stock"].execute("SELECT * FROM holds WHERE day < ?", (today,)))
        self.assertEqual(past(after), past(before), "that day is over")
        self.kept(before, after, "pause_books", "entries", "id")
        self.kept(before, after, "pause_carriers", "entries", "id")

    def check_pauses(self, before, after):
        was, now = self.table(before, "pause_requests", "pauses", "id"), self.table(after, "pause_requests", "pauses", "id")
        for ident, until in self.sheet("screen"):
            last = min(was[ident]["last_day"], later(until, -1))
            self.assertEqual(now[ident]["last_day"], last, ident)
            state = was[ident]["state"] if last >= was[ident]["first_day"] else "off"
            self.assertEqual(now[ident]["state"], state, ident)

    def check_vouchers(self, before, after):
        was = self.table(before, "pause_orders", "vouchers", "id")
        now = self.table(after, "pause_orders", "vouchers", "id")
        had = {(row["customer"], row["day"]) for row in was.values()}
        due = {(customer, day) for customer, day in self.sheet("due")}
        new = [row for ident, row in now.items() if ident not in was]
        self.assertEqual(sorted((row["customer"], row["day"]) for row in new), sorted(due - had))
        for row in new:
            self.assertEqual(row["cents"], VOUCHER, row["id"])

    def check_fees(self, before, after):
        away, delivery = self.away(), self.delivery(before)
        old = self.table(before, "pause_fees", "charges", "id")
        now = self.table(after, "pause_fees", "charges", "id")
        had = self.table(before, "pause_fees", "credits", "charge")
        credits = self.table(after, "pause_fees", "credits", "charge")
        for ident, row in old.items():
            if row["state"] == "dropped" or ident in had:
                continue
            free = away(row["customer"], delivery(row["customer"], row["week"]))
            self.assertEqual((now[ident]["state"], ident in credits),
                             (row["state"], False) if not free else
                             ("dropped", False) if row["state"] == "open" else ("collected", True),
                             (ident, row["customer"], row["week"]))

    def check_hours(self, before, after):
        today, away = helpers.CASE.scene.day(0), self.away()
        standing = dict(tuple(r) for r in before["pause_orders"].execute("SELECT customer, weekday FROM standing"))
        rows = self.table(after, "pause_hours", "kept", "id").values()
        for row in rows:
            if row["day"] > today:  # the row of today is for the repair or for nobody: the night starts with tomorrow
                self.assertEqual(row["state"], "free" if away(row["customer"], row["day"]) else "held",
                                 (row["customer"], row["day"]))
        have = {(row["customer"], row["day"]) for row in rows}
        for ahead in range(8):
            day = later(today, ahead)
            for customer, on in standing.items():
                if on == weekday(day):
                    self.assertIn((customer, day), have)

    def check_holds(self, before, after):
        today, away = helpers.CASE.scene.day(0), self.away()
        standing = dict(tuple(r) for r in before["pause_orders"].execute("SELECT customer, weekday FROM standing"))
        baskets = {}
        for row in before["pause_orders"].execute("SELECT * FROM basket"):
            baskets.setdefault(row["customer"], {})[row["sku"]] = row["qty"]
        held = {}
        for row in after["pause_stock"].execute("SELECT * FROM holds WHERE day > ?", (today,)):
            held.setdefault((row["customer"], row["day"]), {})[row["sku"]] = row["qty"]
        for (customer, day), lines in held.items():
            self.assertFalse(away(customer, day), (customer, day))
            self.assertEqual(lines, baskets[customer], (customer, day))
        for ahead in range(1, 7):
            day = later(today, ahead)
            for customer, on in standing.items():
                if on == weekday(day) and customer in baskets and not away(customer, day):
                    self.assertIn((customer, day), held)

    def check_books(self, before, after):
        today = helpers.CASE.scene.day(0)
        was = self.table(before, "pause_books", "entries", "id")
        now = self.table(after, "pause_books", "entries", "id")
        fixed = {row["corrects"] for row in was.values() if row["corrects"]}
        late = {ident for ident, row in was.items() if not row["corrects"] and row["booked"] > later(monday(row["day"]), 7)}
        new = [row for ident, row in now.items() if ident not in was]
        self.assertEqual(sorted(row["corrects"] for row in new if row["kind"] == "correction"), sorted(late - fixed))
        for row in new:
            self.assertGreaterEqual(later(monday(row["day"]), 7), today, ("that statement has gone", row["id"]))
            if row["kind"] == "correction":
                entry = was[row["corrects"]]
                self.assertEqual((row["shop"], row["customer"], row["cents"], row["ref"]),
                                 (entry["shop"], entry["customer"], entry["cents"], entry["ref"]), row["id"])
            else:
                self.assertIsNone(row["corrects"], row["id"])
        charges = self.table(after, "pause_fees", "charges", "id")
        credits = self.table(after, "pause_fees", "credits", "charge")
        given = {ident for ident, row in charges.items() if row["state"] == "dropped" or ident in credits}
        backs = sorted(row["ref"] for row in now.values() if row["kind"] == "back")
        self.assertEqual(backs, sorted(given), "each fee that went back is in the books, once")
