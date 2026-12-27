import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.shift_clocks import store as clock_store
from checkout_api.shift_clocks import take
from ledger_service.shift_books import store as book_store
from ledger_service.shift_fund import store as fund_store
from settlement_worker.shift_pay import store as pay_store

DAYS = ["2026-04-%02d" % day for day in range(6, 15)]


def at(day, time):
    return "%sT%s:00Z" % (DAYS[day], time)


class Item(unittest.TestCase):
    """The night jobs run as the night runs them, by their command. What a function in them is called or takes is up to whoever
    puts it right. Messages of the terminals and the desk go in as they come, through take()."""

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

    def put(self, path, sql, rows):
        conn = sqlite3.connect(path)
        for row in rows:
            conn.execute(sql, row)
        conn.commit()
        conn.close()

    def job(self, repo, module, path, *words):
        helpers.play(repo, path, [["%s.%s" % (repo.replace("-", "_"), module), "--store", path] + list(words)])

    def clocks(self, nights, held=()):
        """nights: [(index of the day of the run, [messages before it])]. held: (badge, driver) that had it long before.
        Returns [(driver, day, start, end)] of the stints."""
        path = self.store(clock_store)
        self.put(path, "INSERT INTO badges VALUES (?, ?, '2026-01-05T08:00:00Z')", held)
        number = 0
        for day, messages in nights:
            conn = clock_store.connect(path)
            for message in messages:
                if message[0] == "desk":
                    _, badge, driver, when = message
                    take.take(conn, {"type": "badge", "badge": badge, "driver": driver, "at": when})
                else:
                    number += 1
                    kind, badge, when = message
                    take.take(conn, {"type": "tap", "tap": "TP-%d" % number, "terminal": "g-1", "badge": badge, "name": "",
                                     "kind": kind, "at": when})
            conn.commit()
            conn.close()
            self.job("checkout-api", "shift_clocks", path, "close", "--day", DAYS[day])
        return self.rows(path, "SELECT driver, day, start, end FROM stints WHERE state = 'ok' ORDER BY start, driver")

    def test_cause_badge_who_had_it_at_the_tap(self):
        """A badge that goes from hand to hand: at noon, and again early the next morning before the night run."""
        came = [("desk", "B-901", "DR-1", at(0, "05:00")), ("in", "B-901", at(0, "06:00")), ("out", "B-901", at(0, "11:00")),
                ("desk", "B-901", "DR-2", at(0, "12:00")), ("desk", "B-902", "DR-4", at(0, "12:30")),
                ("in", "B-901", at(0, "13:00")), ("out", "B-901", at(0, "18:00")), ("desk", "B-901", "DR-3", at(1, "03:00"))]
        self.assertEqual(self.clocks([(1, came)]), [("DR-1", DAYS[0], at(0, "06:00"), at(0, "11:00")),
                                                    ("DR-2", DAYS[0], at(0, "13:00"), at(0, "18:00"))])

    def test_cause_badge_one_that_was_never_handed_out_again(self):
        came = [("in", "B-17", at(0, "06:00")), ("in", "B-18", at(0, "06:05")), ("out", "B-17", at(0, "11:00")),
                ("out", "B-18", at(0, "12:00"))]
        self.assertEqual(self.clocks([(1, came)], [("B-17", "DR-7"), ("B-18", "DR-8")]), [
            ("DR-7", DAYS[0], at(0, "06:00"), at(0, "11:00")), ("DR-8", DAYS[0], at(0, "06:05"), at(0, "12:00"))])

    def test_cause_midnight_a_shift_that_ends_the_next_day(self):
        came = [("desk", "B-17", "DR-7", at(0, "05:00")), ("desk", "B-18", "DR-8", at(0, "05:00")), ("in", "B-17", at(0, "16:00")), ("in", "B-18", at(0, "17:00")), ("out", "B-18", at(0, "23:00")),
                ("out", "B-17", at(1, "00:40"))]
        self.assertEqual(self.clocks([(1, came), (2, [])]), [
            ("DR-7", DAYS[0], at(0, "16:00"), at(1, "00:40")), ("DR-8", DAYS[0], at(0, "17:00"), at(0, "23:00"))])

    def test_cause_midnight_a_forgotten_tap_is_no_stint(self):
        """Not over night into the next day either when it is longer than a shift can be."""
        came = [("desk", "B-17", "DR-7", at(0, "05:00")), ("desk", "B-18", "DR-8", at(0, "05:00")), ("in", "B-17", at(0, "07:00")),
                ("out", "B-18", at(0, "15:00"))]
        later = [("out", "B-17", at(1, "07:30")), ("in", "B-18", at(1, "08:00")), ("out", "B-18", at(1, "14:00"))]
        self.assertEqual(self.clocks([(1, came), (2, later)]), [
            ("DR-8", DAYS[1], at(1, "08:00"), at(1, "14:00"))])

    def pay(self, stints, rates=(("veldhof", "2026-01-05", 2400),), nights=(1,), later=()):
        """stints: (driver, carrier, day, start time, end time). later: more, added after the first night. Returns
        {(driver, day): (cents, meal cents)}."""
        path, clocks = self.store(pay_store), self.store(clock_store)
        self.put(path, "INSERT INTO rates VALUES (?, ?, ?, '2026-01-05')", rates)
        number = 0
        for index, night in enumerate(nights):
            came = stints if not index else later if index == 1 else ()
            for driver, carrier, day, start, end in came:
                number += 1
                self.put(clocks, "INSERT OR IGNORE INTO drivers VALUES (?, 'x', ?)", [(driver, carrier)])
                self.put(clocks, "INSERT INTO stints VALUES (?, ?, ?, ?, ?, 'ok', 'desk')",
                         [("ST-%d" % number, driver, DAYS[day], at(day, start), at(day, end))])
            self.job("settlement-worker", "shift_pay", path, "run", "--day", DAYS[night], "--stints", clocks)
        meals = dict(((r[0], r[1]), r[2]) for r in self.rows(path, "SELECT driver, day, SUM(cents) FROM meals GROUP BY driver, day"))
        return {(driver, DAYS.index(day)): (cents, meals.get((driver, day), 0))
                for driver, day, cents in self.rows(path, "SELECT driver, day, SUM(cents) FROM lines GROUP BY driver, day")}

    def test_cause_break_a_shift_is_one(self):
        """Rounded once, and the break that was tapped out counts for the half hour. 2400 an hour is 600 a quarter."""
        found = self.pay([
            ("DR-1", "veldhof", 0, "07:00", "10:08"), ("DR-1", "veldhof", 0, "10:38", "13:46"),  # 6:16 in, 30 away
            ("DR-2", "veldhof", 0, "07:00", "11:00"), ("DR-2", "veldhof", 0, "11:15", "15:15"),  # 8:00 in, 15 away
            ("DR-3", "veldhof", 0, "07:00", "10:00"), ("DR-3", "veldhof", 0, "11:45", "14:45"),  # 6:00 in, 105 away
            ("DR-4", "veldhof", 0, "07:00", "10:00"), ("DR-4", "veldhof", 0, "10:05", "13:06"),  # 6:01 in, 5 away
            ("DR-5", "veldhof", 0, "07:00", "12:00"), ("DR-5", "veldhof", 0, "12:45", "17:15"),  # 9:30 in: meal money
            ("DR-6", "veldhof", 0, "05:00", "10:00"), ("DR-6", "veldhof", 0, "12:30", "17:00"),  # two shifts, 5:00 and 4:30
            ("DR-7", "veldhof", 0, "07:00", "14:00")])
        self.assertEqual(found, {("DR-1", 0): (15000, 0), ("DR-2", 0): (18600, 0), ("DR-3", 0): (14400, 0),
                                 ("DR-4", 0): (13200, 0), ("DR-5", 0): (22800, 700), ("DR-6", 0): (22800, 0),
                                 ("DR-7", 0): (15600, 0)})

    def test_cause_break_a_stint_the_desk_adds_later(self):
        """Another shift of that day is paid as well, and what was paid stays paid."""
        found = self.pay([("DR-1", "veldhof", 0, "07:00", "11:00")], nights=(1, 2),
                         later=[("DR-1", "veldhof", 0, "17:00", "19:00")])
        self.assertEqual(found, {("DR-1", 0): (14400, 0)})

    def test_cause_rate_of_the_day_of_the_work(self):
        rates = (("veldhof", "2026-01-05", 2000), ("veldhof", "2026-03-02", 2400), ("veldhof", DAYS[1], 3000),
                 ("brandts", "2026-01-05", 2800), ("veldhof", "2026-05-04", 4000))
        found = self.pay([("DR-1", "veldhof", 0, "07:00", "11:00"), ("DR-1", "veldhof", 1, "07:00", "11:00"),
                          ("DR-2", "brandts", 1, "07:00", "11:00")], rates, nights=(3,))
        self.assertEqual(found, {("DR-1", 0): (9600, 0), ("DR-1", 1): (12000, 0), ("DR-2", 1): (11200, 0)})

    def lines(self, rows):
        """A store of the pay with these lines: (id, driver, carrier, index of the day, time, cents, corrects)."""
        path = self.store(pay_store)
        self.put(path, "INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, 240, ?, 'open', ?, NULL, ?)", [
            (ident, driver, carrier, DAYS[day], at(day, time), at(day, "23:00"), cents, DAYS[day + 1], corrects)
            for ident, driver, carrier, day, time, cents, corrects in rows])
        return path

    def booked(self, module, store, command, table, carrier):
        """The refs that are booked after lines of a driver came in over two nights."""
        came = [("PL-1", "DR-1", carrier, 0, "07:00", 9600, None), ("PL-2", "DR-1", carrier, 0, "17:00", 9000, None),
                ("PL-3", "DR-2", carrier, 0, "07:00", 9600, None), ("PL-4", "DR-1", carrier, 1, "07:00", 9600, None),
                ("PL-5", "DR-1", carrier, 0, "07:00", 9600, None),  # PL-1, made again
                ("PL-6", "DR-1", carrier, 0, "07:00", -600, "PL-1")]
        path, pay = self.store(store), self.lines(came[:3])
        self.job("ledger-service", module, path, command, "--day", DAYS[2], "--lines", pay)
        more = self.lines(came[3:])
        conn = sqlite3.connect(more)
        rows = conn.execute("SELECT * FROM lines").fetchall()
        conn.close()
        self.put(pay, "INSERT INTO lines VALUES (%s)" % ", ".join("?" * 12), rows)
        self.job("ledger-service", module, path, command, "--day", DAYS[3], "--lines", pay)
        return sorted(ref for ref, in self.rows(path, "SELECT ref FROM " + table))

    def test_cause_books_every_shift_once(self):
        self.assertEqual(self.booked("shift_books", book_store, "book", "entries", "veldhof"),
                         ["PL-1", "PL-2", "PL-3", "PL-4", "PL-6"])

    def test_sibling_the_fund_has_every_shift_once(self):
        self.assertEqual(self.booked("shift_fund", fund_store, "run", "contributions", "brandts"),
                         ["PL-1", "PL-2", "PL-3", "PL-4", "PL-6"])

    # the records

    def test_repair_of_the_stints_the_pay_the_books_and_the_hours(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({"": self.stays, "badge": self.of_fault("badge"), "midnight": self.of_fault("midnight"),
                               "break": self.of_fault("break"), "rate": self.check_rates, "books": self.check_books})

    def kept(self, old, new, table, key, free):
        """The rows of a table that were there are there, and nothing in them has changed but what free(row) says."""
        rows = lambda conn: {r[key]: dict(r) for r in conn.execute("SELECT * FROM " + table)}
        was, now = rows(old), rows(new)
        self.assertEqual(set(was) - set(now), set(), table)
        for ident, row in was.items():
            here, loose = now.get(ident, row), free(row)
            self.assertEqual({k: here[k] for k in row if k not in loose}, {k: row[k] for k in row if k not in loose}, ident)
        return was, now

    def stays(self, before, after):
        """What happened at the gate, what the desk added and what was sent stay. And whoever no fault touched has what is
        right."""
        taps, now = self.kept(before["shift_clocks"], after["shift_clocks"], "taps", "id", lambda row: ("stint",))
        self.assertEqual(set(now) - set(taps), set(), "nobody tapped that")
        self.kept(before["shift_clocks"], after["shift_clocks"], "stints", "id",
                  lambda row: () if row["closed_by"] == "desk" else ("driver", "day", "start", "end", "state"))
        unsent = lambda row: ("minutes", "cents") if row["state"] == "open" else ()
        self.kept(before["shift_pay"], after["shift_pay"], "lines", "id", unsent)
        self.kept(before["shift_pay"], after["shift_pay"], "meals", "id", unsent)
        open_from = max(r[0] for r in before["shift_books"].execute("SELECT sent_on FROM statements"))
        entries, new = self.kept(before["shift_books"], after["shift_books"], "entries", "id",
                                 lambda row: ("cents",) if row["day"] >= open_from else ())
        for ident in set(new) - set(entries):
            self.assertGreaterEqual(new[ident]["day"], open_from, "that week is closed")
        scene = helpers.CASE.scene
        faulty = {tuple(key) for keys in scene.of_fault.values() for key in keys}
        everyone = set(scene.due) | {(r[0], r[1]) for r in after["shift_pay"].execute("SELECT driver, day FROM lines")}
        self.right_for(everyone - faulty, after)
        self.shares(before, after)

    def shares(self, before, after):
        """A share of the sector fund stays, and a new one is that of its line. Whether it is booked by the repair or by the
        night run after it is left open."""
        was, now = self.kept(before["shift_fund"], after["shift_fund"], "contributions", "ref", lambda row: ())
        lines = {r["id"]: r for r in after["shift_pay"].execute("SELECT * FROM lines")}
        for ref in sorted(set(now) - set(was)):
            line, row, due = lines.get(ref), now[ref], None  # no share for no line, or for a carrier that is not in the fund
            if line and line["carrier"] == "brandts":
                due = (line["carrier"], line["driver"], line["from_at"], line["day"], line["cents"] * 25 // 1000)
            self.assertEqual((row["carrier"], row["driver"], row["from_at"], row["work_day"], row["cents"]), due, ref)

    def of_fault(self, name):
        return lambda before, after: self.right_for(set(helpers.CASE.scene.of_fault[name]), after)

    def paid(self, total, rows, rates):
        """The paid minutes a sum stands for, at one of the rates: whole quarters. A cent a row for the rounding."""
        for rate in rates:
            minutes = int(round(total * 4.0 / rate)) * 15
            if abs(minutes * rate / 60.0 - total) <= max(rows, 1):
                return minutes
        return "%d cents are no whole quarters" % total

    def right_for(self, keys, after):
        """For these drivers and days: the stints, what is paid for them at whatever rate, the meal money and the hours."""
        scene = helpers.CASE.scene
        carrier = dict(tuple(r) for r in after["shift_clocks"].execute("SELECT id, carrier FROM drivers"))
        stints, lines, meals = {}, {}, {}
        for row in after["shift_clocks"].execute("SELECT driver, day, start, end FROM stints WHERE state = 'ok'"):
            stints.setdefault((row[0], row[1]), []).append((row[2], row[3]))
        for driver, day, cents in after["shift_pay"].execute("SELECT driver, day, cents FROM lines"):
            lines.setdefault((driver, day), []).append(cents)
        for driver, day, cents in after["shift_pay"].execute("SELECT driver, day, cents FROM meals"):
            meals[(driver, day)] = meals.get((driver, day), 0) + cents
        totals = {(r[0], r[1]): r[2] for r in after["shift_totals"].execute("SELECT driver, day, minutes FROM totals")}
        true = {}
        for driver, start, end in scene.true_stints:
            true.setdefault((driver, start[:10]), []).append((start, end))
        for key in sorted(keys):
            driver = key[0]
            self.assertEqual(sorted(stints.get(key, [])), sorted(true.get(key, [])), key)
            cents, meal, worked = scene.due.get(key, (0, 0, 0))
            old = scene.rates[carrier[driver]][0]
            found = lines.get(key, [])
            self.assertEqual(self.paid(sum(found), len(found), scene.rates[carrier[driver]]), self.paid(cents, 4, (old,)), key)
            self.assertEqual(meals.get(key, 0), meal, key)
            self.assertEqual(totals.get(key, 0), worked, key)

    def check_rates(self, before, after):
        """All that was paid is at the rate of the day of the work: none of these days is at a new rate yet."""
        scene = helpers.CASE.scene
        carrier = dict(tuple(r) for r in after["shift_clocks"].execute("SELECT id, carrier FROM drivers"))
        for driver, total, rows in after["shift_pay"].execute("SELECT driver, SUM(cents), COUNT(*) FROM lines GROUP BY driver, day"):
            self.assertIsInstance(self.paid(total, rows, scene.rates[carrier[driver]][:1]), int, driver)

    def check_books(self, before, after):
        """An account says what the pay says, for each driver and day."""
        sums = lambda conn, sql: {tuple(r[:3]): r[3] for r in conn.execute(sql) if r[3]}
        self.assertEqual(
            sums(after["shift_books"], "SELECT carrier, driver, work_day, SUM(cents) FROM entries GROUP BY 1, 2, 3"),
            sums(after["shift_pay"], "SELECT carrier, driver, day, SUM(cents) FROM lines GROUP BY 1, 2, 3"))
