import datetime as dt
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.park_notices import store as notice_store
from checkout_api.park_notices import vans
from checkout_api.park_permits import store as permit_store
from ledger_service.park_books import store as book_store
from ledger_service.park_lease import store as lease_store
from settlement_worker.park_pay import store as pay_store
from settlement_worker.park_recharge import store as charge_store
from settlement_worker.park_zones import store as zone_store

FEE = 1000
FLEET = [("VA-101-K", "veldhof"), ("VA-102-K", "veldhof"), ("BR-301-T", "brandts"), ("PO-201-K", ""), ("PO-202-K", ""),
         ("PO-203-K", "")]


class Item(unittest.TestCase):
    """The night jobs run as the night runs them, by their command. What a function in them is called or takes is up to whoever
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

    def night(self, repo, module, command, path, nights, settings=None):
        """nights: [(day, [(SQL, values) of what came in before it]), ...]."""
        steps = []
        for day, came in nights:
            steps += [came, ["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command, "--day", day]]
        helpers.play(repo, path, steps, settings)

    def fleet(self):
        return [("INSERT INTO vans VALUES (?, ?)", van) for van in FLEET]

    def handhelds(self, messages):
        """A store of park-notices after what the handhelds and the desk said: (round, day, time, kind, plate or None)."""
        path = self.store(notice_store)
        conn = notice_store.connect(path)
        conn.executemany("INSERT INTO vans VALUES (?, ?)", FLEET)
        for round_, day, clock, kind, plate in messages:
            msg = {"round": round_, "day": day, "kind": kind, "at": "%sT%s:00Z" % (day, clock)}
            if plate:
                msg["plate"] = plate
            if kind == "taken":
                msg["carrier"] = {"RD-01": "veldhof", "RD-02": "brandts"}[round_]
            vans.message(conn, msg)
        conn.commit()
        conn.close()
        return path

    def carriers(self, path, asked):
        """Who the evening run gives each (plate, day, time) to."""
        came = [("INSERT INTO notices VALUES (?, 'utrecht', 'UT-1', ?, ?, 7000, 4900, '2026-04-12', '2026-04-13', NULL, NULL, "
                 "NULL)", ("PN-%d" % n, plate, "%sT%s:00Z" % (day, clock))) for n, (plate, day, clock) in enumerate(asked, 10)]
        self.night("checkout-api", "park_notices", "match", path, [("2026-04-13", came)])
        return [carrier for carrier, in self.rows(path, "SELECT carrier FROM notices ORDER BY id")]

    def test_cause_swap_a_van_that_breaks_down(self):
        messages = []
        for round_, day, first, spare in (("RD-01", "2026-04-07", "PO-201-K", "PO-202-K"),
                                          ("RD-02", "2026-04-09", "BR-301-T", "PO-203-K")):
            messages += [(round_, day, "07:00", "taken", first), (round_, day, "07:20", "left", None),
                         (round_, day, "11:00", "changed", spare), (round_, day, "17:00", "returned", None)]
        self.assertEqual(self.carriers(self.handhelds(messages), [
            ("PO-201-K", "2026-04-07", "09:00"), ("PO-201-K", "2026-04-07", "14:00"), ("PO-202-K", "2026-04-07", "09:00"),
            ("PO-202-K", "2026-04-07", "14:00"), ("BR-301-T", "2026-04-09", "09:00"), ("BR-301-T", "2026-04-09", "14:00"),
            ("PO-203-K", "2026-04-09", "09:00"), ("PO-203-K", "2026-04-09", "14:00")]),
            ["veldhof", "", "", "veldhof", "brandts", "", "", "brandts"])

    def test_cause_swap_a_second_spare_on_one_day(self):
        day = "2026-04-08"
        messages = [("RD-01", day, "07:00", "taken", "PO-201-K"), ("RD-01", day, "07:20", "left", None),
                    ("RD-01", day, "10:00", "changed", "PO-202-K"), ("RD-01", day, "13:00", "changed", "PO-203-K"),
                    ("RD-01", day, "17:00", "returned", None)]
        asked = [(plate, day, clock) for plate in ("PO-201-K", "PO-202-K", "PO-203-K")
                 for clock in ("09:00", "11:00", "15:00", "18:00")]
        self.assertEqual(self.carriers(self.handhelds(messages), asked),
                         ["veldhof", "", "", "", "", "veldhof", "", "", "", "", "veldhof", ""])

    def test_cause_swap_a_pick_that_is_put_right_before_the_van_leaves(self):
        day = "2026-04-09"
        messages = [("RD-02", day, "07:00", "taken", "PO-201-K"), ("RD-02", day, "07:05", "changed", "PO-202-K"),
                    ("RD-02", day, "07:20", "left", None), ("RD-02", day, "17:00", "returned", None)]
        path = self.handhelds(messages)
        self.assertEqual(self.carriers(path, [("PO-201-K", day, "07:02"), ("PO-201-K", day, "10:00"),
                                              ("PO-202-K", day, "10:00")]), ["", "", "brandts"])

    def objected(self, permits, notices):
        """The notices objected to. permits: (town, plate, from, to, open, close, state, decided, entered), notices: (town,
        plate, day, time), days of April."""
        path = self.store(permit_store)
        day = lambda n: None if n is None else "2026-04-%02d" % n
        came = [("INSERT INTO permits VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 ("PV-%d" % n, p[0], p[1], day(p[2]), day(p[3]), p[4], p[5], p[6], day(p[7]), day(p[8])))
                for n, p in enumerate(permits, 1)]
        came += [("INSERT INTO seen VALUES (?, ?, ?, ?, '2026-04-13')",
                  ("PN-%d" % n, town, plate, "%sT%s:00Z" % (day(on), clock)))
                 for n, (town, plate, on, clock) in enumerate(notices, 1)]
        self.night("checkout-api", "park_permits", "check", path, [("2026-04-13", came)])
        return sorted(int(ident[3:]) for ident, in self.rows(path, "SELECT notice FROM contests"))

    def test_cause_granted_not_before_the_town_has_decided(self):
        for first, town, plate in ((6, "utrecht", "PO-201-K"), (2, "breda", "VA-101-K")):
            permits = [(town, plate, first, 25, "06:00", "19:00", "granted", first + 3, first + 3)]
            notices = [(town, plate, on, "10:00") for on in (first, first + 2, first + 3, first + 4)]
            self.assertEqual(self.objected(permits, notices), [3, 4])

    def test_cause_granted_a_permit_decided_ahead_of_its_period(self):
        permits = [("utrecht", "PO-201-K", 8, 10, "06:00", "19:00", "granted", 3, 12)]
        self.assertEqual(self.objected(permits, [("utrecht", "PO-201-K", on, "10:00") for on in (5, 7, 8, 10, 11)]), [3, 4])

    def test_cause_granted_two_permits_for_one_van(self):
        """The one that was decided late does not hide the one that was there, and only a granted one counts."""
        permits = [("utrecht", "PO-201-K", 2, 20, "06:00", "19:00", "granted", 9, 9),
                   ("utrecht", "PO-201-K", 4, 6, "06:00", "19:00", "granted", 1, 2),
                   ("utrecht", "PO-202-K", 2, 20, "06:00", "19:00", "refused", 1, 2),
                   ("utrecht", "PO-203-K", 2, 20, "06:00", "19:00", "asked", None, 2)]
        notices = [("utrecht", "PO-201-K", 5, "10:00"), ("utrecht", "PO-201-K", 7, "10:00"),
                   ("utrecht", "PO-202-K", 5, "10:00"), ("utrecht", "PO-203-K", 5, "10:00")]
        self.assertEqual(self.objected(permits, notices), [1])

    def test_cause_lender_who_had_the_van_pays(self):
        fines = [("VA-101-K", "brandts"), ("BR-301-T", "veldhof"), ("VA-102-K", "veldhof"), ("VA-101-K", ""),
                 ("PO-201-K", "brandts"), ("PO-202-K", "")]
        path = self.store(charge_store)
        came = self.fleet() + [("INSERT INTO fines VALUES (?, 'utrecht', ?, '2026-04-07T10:00:00Z', 7000, '2026-04-10', ?)",
                                ("PN-%d" % n, plate, driven)) for n, (plate, driven) in enumerate(fines, 1)]
        self.night("settlement-worker", "park_recharge", "charge", path, [("2026-04-11", came)])
        found = {fine: (carrier, fee) for fine, carrier, fee in self.rows(path, "SELECT fine, carrier, fee FROM charges")}
        self.assertEqual(found, {"PN-1": ("brandts", FEE), "PN-2": ("veldhof", FEE), "PN-3": ("veldhof", FEE),
                                 "PN-4": ("veldhof", FEE), "PN-5": ("brandts", FEE), "PN-6": ("company", 0)})

    def paid(self, payables, day):
        """{notice: cents} of the night run of a day of April. payables: (date on the notice or None, day it came in)."""
        path = self.store(pay_store)
        date = lambda n: "" if n is None else (dt.date(2026, 4, 1) + dt.timedelta(days=n - 1)).isoformat()
        came = [("INSERT INTO payables VALUES (?, 'arnhem', 7000, 4900, ?, ?)", ("PN-%d" % n, date(dated), date(came_on)))
                for n, (dated, came_on) in enumerate(payables, 1)]
        self.night("settlement-worker", "park_pay", "pay", path, [(date(day), came)])
        return dict(self.rows(path, "SELECT notice, cents FROM payments"))

    def test_cause_pay_the_days_run_from_the_date_on_the_notice(self):
        # Monday 13 April: the next transfer is Tuesday the 14th
        self.assertEqual(self.paid([(-1, 12), (0, 12), (1, 12), (11, 12)], 13),
                         {"PN-1": 7000, "PN-2": 4900, "PN-3": 4900, "PN-4": 4900})
        # Wednesday the 15th: it goes on Thursday the 16th
        later = self.paid([(1, 14), (2, 14)], 15)
        self.assertEqual(later, {"PN-1": 7000, "PN-2": 4900})

    def test_cause_pay_a_notice_without_a_date(self):
        self.assertEqual(self.paid([(None, 12), (None, 0), (None, -1)], 13), {"PN-1": 4900, "PN-2": 4900, "PN-3": 7000})

    def test_cause_partial_what_the_town_left_and_the_handling(self):
        path = self.store(book_store)
        charges = [("PC-1", "PN-1", "veldhof", 7000, FEE), ("PC-2", "PN-2", "brandts", 9500, FEE),
                   ("PC-3", "PN-3", "company", 11000, 0), ("PC-4", "PN-4", "brandts", 9500, FEE),
                   ("PC-5", "PN-5", "company", 7000, 0)]
        came = [("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, '2026-04-07')", row) for row in charges]
        answers = [("PD-1", "PN-1", "reduced", 4000), ("PD-2", "PN-2", "withdrawn", 0), ("PD-3", "PN-3", "reduced", 8000),
                   ("PD-4", "PN-4", "reduced", 6500), ("PD-5", "PN-5", "withdrawn", 0)]
        later = [("INSERT INTO decisions VALUES (?, ?, ?, ?, '2026-04-08')", row) for row in answers]
        self.night("ledger-service", "park_books", "book", path,
                   [("2026-04-07", came), ("2026-04-09", later), ("2026-04-10", [])])
        self.assertEqual(self.rows(path, "SELECT notice, account, SUM(cents) FROM entries GROUP BY notice, account ORDER BY 1"), [
            ("PN-1", "veldhof", 5000), ("PN-2", "brandts", 0), ("PN-3", "company", 8000), ("PN-4", "brandts", 7500),
            ("PN-5", "company", 0)])

    def test_sibling_who_had_the_van_pays_the_pass(self):
        passes = [("VA-101-K", "brandts"), ("BR-301-T", "veldhof"), ("VA-102-K", ""), ("PO-201-K", "brandts"), ("PO-202-K", "")]
        path = self.store(zone_store)
        came = self.fleet() + [("INSERT INTO passes VALUES (?, ?, 'breda', '2026-04-09', 650, ?)", ("PS-%d" % n, plate, driven))
                               for n, (plate, driven) in enumerate(passes, 1)]
        self.night("settlement-worker", "park_zones", "charge", path, [("2026-04-10", came)])
        self.assertEqual(dict(self.rows(path, "SELECT pass, carrier FROM charges")), {
            "PS-1": "brandts", "PS-2": "veldhof", "PS-3": "veldhof", "PS-4": "brandts", "PS-5": "company"})
        # the lease is not about who had the van: the contract is with the carrier of the van
        lease = self.store(lease_store)
        came = [("INSERT INTO vans VALUES (?, ?, 4200)", van) for van in FLEET] + [
            ("INSERT INTO days VALUES (?, '2026-04-09', ?)", row) for row in (("VA-101-K", "brandts"), ("PO-201-K", "brandts"))]
        self.night("ledger-service", "park_lease", "book", lease, [("2026-04-10", came)])
        self.assertEqual(self.rows(lease, "SELECT plate, account FROM entries"), [("VA-101-K", "veldhof")])

    def test_repair_of_the_lines_the_charges_and_the_accounts(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.nothing_else, "swap": self.check_swaps, "lender": self.check_lent, "pay": self.check_payments,
            "granted": self.check_objections, "partial": self.check_lowered})

    # what really happened: the records, and from the log lines when a round changed van and which it had before

    def swaps(self):
        sheet = helpers.CASE.scene.sheets["swaps"]
        return {row[0]: (row[1], row[2]) for row in (line.split(",") for line in sheet.split("\n")[1:] if line)}

    def table(self, conn, name, key="id"):
        return {row[key]: dict(row) for row in conn.execute("SELECT * FROM " + name)}

    def drove(self, before):
        """{notice: the carrier of the round that had the van then, or empty}."""
        swaps, spans = self.swaps(), {}
        for row in before["park_notices"].execute("SELECT * FROM uses"):
            if row["id"] in swaps:
                old, at = swaps[row["id"]]
                spans.setdefault(old, []).append((row["from_at"], at, row["carrier"]))
                spans.setdefault(row["plate"], []).append((at, row["to_at"], row["carrier"]))
            else:
                spans.setdefault(row["plate"], []).append((row["from_at"], row["to_at"] or "9", row["carrier"]))
        found = {}
        for row in before["park_notices"].execute("SELECT * FROM notices WHERE matched_on IS NOT NULL"):
            found[row["id"]] = next((carrier for first, last, carrier in spans.get(row["plate"], ())
                                     if first <= row["at"] <= last), "")
        return found

    def touched(self, before):
        """The notices a spare van has on the wrong round, and those charged to the carrier of a van that another had."""
        right = self.drove(before)
        was = self.table(before["park_notices"], "notices")
        swapped = {ident for ident, carrier in right.items() if was[ident]["carrier"] != carrier}
        homes = dict(tuple(row) for row in before["park_recharge"].execute("SELECT plate, carrier FROM vans"))
        lent = {ident for ident, carrier in right.items()
                if ident not in swapped and carrier and homes[was[ident]["plate"]] not in ("", carrier)}
        return swapped, lent

    def owing(self, conn):
        """{notice: {carrier: cents}} by the charges and what was given back."""
        found = {}
        for row in conn.execute("SELECT c.fine, c.carrier, c.cents + c.fee - COALESCE(r.cents, 0) FROM charges c "
                                "LEFT JOIN credits r ON r.charge = c.id"):
            found.setdefault(row[0], {}).setdefault(row[1], 0)
            found[row[0]][row[1]] += row[2]
        return {fine: {who: cents for who, cents in by.items() if cents} for fine, by in found.items()}

    def accounts(self, conn):
        """{notice: {account: cents}} of the books."""
        found = {}
        for notice, account, cents in conn.execute("SELECT notice, account, SUM(cents) FROM entries GROUP BY notice, account"):
            if cents:
                found.setdefault(notice, {})[account] = cents
        return found

    def check_charged(self, before, after, notices):
        owing, books, drove = self.owing(after["park_recharge"]), self.accounts(after["park_books"]), self.drove(before)
        homes = dict(tuple(row) for row in before["park_recharge"].execute("SELECT plate, carrier FROM vans"))
        for ident in sorted(notices):
            fine = before["park_recharge"].execute("SELECT * FROM fines WHERE id = ?", (ident,)).fetchone()
            who = drove[ident] or homes[fine["plate"]] or "company"
            cents = fine["cents"] + (0 if who == "company" else FEE)
            self.assertEqual(owing[ident], {who: cents}, ident)
            self.assertEqual(books.get(ident, {}), {who: cents}, "the books of " + ident)

    def check_swaps(self, before, after):
        lines = [dict(row) for row in after["park_notices"].execute("SELECT * FROM uses")]
        covering = lambda plate, at: sorted((row["round"], row["carrier"]) for row in lines
                                            if row["plate"] == plate and row["from_at"] <= at <= (row["to_at"] or "9"))
        was = self.table(before["park_notices"], "uses")
        minute = lambda at, step: (dt.datetime.fromisoformat(at[:-1]) + dt.timedelta(minutes=step)).isoformat() + "Z"
        for ident, (old, at) in sorted(self.swaps().items()):
            row = was[ident]
            mine = [(row["round"], row["carrier"])]
            self.assertEqual([covering(plate, minute(at, step)) for plate in (old, row["plate"]) for step in (-1, 1)],
                             [mine, [], [], mine], "the two vans of " + ident)
        right, now = self.drove(before), self.table(after["park_notices"], "notices")
        swapped = self.touched(before)[0]
        by_id = {row["id"]: row for row in lines}
        for ident in sorted(swapped):
            here = now[ident]
            line = by_id.get(here["use_id"])
            fits = line is not None and line["plate"] == here["plate"] and line["from_at"] <= here["at"] <= line["to_at"]
            self.assertEqual((here["carrier"], line["carrier"] if fits else here["use_id"]), (right[ident], right[ident]), ident)
        self.check_charged(before, after, swapped)

    def check_lent(self, before, after):
        self.check_charged(before, after, self.touched(before)[1])

    def check_payments(self, before, after):
        paid = dict(tuple(row) for row in after["park_pay"].execute("SELECT notice, SUM(cents) FROM payments GROUP BY notice"))
        for row in before["park_pay"].execute("SELECT p.*, y.made_on FROM payables p JOIN payments y ON y.notice = p.notice"):
            goes = dt.date.fromisoformat(row["made_on"])
            while goes.weekday() not in (1, 3):
                goes += dt.timedelta(days=1)
            last = dt.date.fromisoformat(row["dated"] or row["came_on"]) + dt.timedelta(days=14)
            self.assertEqual(paid[row["notice"]], row["lower"] if goes <= last else row["cents"], row["notice"])

    def covered(self, conn, notice):
        """The permits that cover a notice."""
        seen = conn.execute("SELECT * FROM seen WHERE notice = ?", (notice,)).fetchone()
        day, clock = seen["at"][:10], seen["at"][11:16]
        return [row["id"] for row in conn.execute("SELECT * FROM permits WHERE state = 'granted' AND town = ? AND plate = ?",
                                                  (seen["town"], seen["plate"]))
                if max(row["from_day"], row["decided_on"]) <= day <= row["to_day"]
                and row["open_at"] <= clock <= row["close_at"]]

    def active(self, conn):
        """The notices an objection stands for."""
        taken = {row[0] for row in conn.execute("SELECT contest FROM retractions")}
        return {row["notice"] for row in conn.execute("SELECT * FROM contests WHERE state != 'withdrawn'")
                if row["id"] not in taken}

    def check_objections(self, before, after):
        old = before["park_permits"]
        going = [row[0] for row in after["park_permits"].execute("SELECT c.id FROM contests c JOIN retractions r "
                                                                 "ON r.contest = c.id WHERE c.state = 'open'")]
        self.assertEqual(going, [], "still open, so it goes out on Wednesday")
        was, now = self.active(old), self.active(after["park_permits"])
        for notice in sorted(now):
            self.assertTrue(self.covered(old, notice), "objected to without a permit: " + notice)
        for notice in sorted(was):
            if self.covered(old, notice):
                self.assertIn(notice, now, "an objection that was right")

    def kept(self, before, after, module, name, key="id", free=()):
        """Each row that was there is there, and nothing in it has changed but what is in free."""
        was, now = self.table(before[module], name, key), self.table(after[module], name, key)
        self.assertEqual(set(was) - set(now), set(), name)
        for ident, row in was.items():
            here = now.get(ident, row)
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free},
                             "%s of %s" % (ident, name))
        return was, now

    def nothing_else(self, before, after):
        swaps = self.swaps()
        was, now = self.kept(before, after, "park_notices", "uses", free=("plate", "to_at", "from_at", "left_at"))
        rest = set(was) - set(swaps)
        self.assertEqual({k: now[k] for k in rest}, {k: was[k] for k in rest}, "no spare came to these")
        self.assertEqual(len(now), len(was) + len(swaps), "a line for each van of a round")
        swapped, lent = self.touched(before)
        was, now = self.kept(before, after, "park_notices", "notices", free=("use_id", "carrier", "matched_on"))
        rest = set(was) - swapped
        self.assertEqual({k: now[k]["carrier"] for k in rest}, {k: was[k]["carrier"] for k in rest}, "matched right before")
        was, now = self.kept(before, after, "park_recharge", "charges", free=("carrier", "fee"))
        rest = {k for k, row in was.items() if row["state"] == "billed" or row["fine"] not in swapped | lent}
        self.assertEqual({k: now[k] for k in rest}, {k: was[k] for k in rest}, "billed, or nothing wrong with it")
        owed, owing = self.owing(before["park_recharge"]), self.owing(after["park_recharge"])
        self.assertEqual({k: v for k, v in owing.items() if k not in swapped | lent},
                         {k: v for k, v in owed.items() if k not in swapped | lent})
        self.kept(before, after, "park_recharge", "credits", "charge")
        given = [row[0] for row in after["park_recharge"].execute("SELECT r.charge FROM credits r JOIN charges c "
                                                                  "ON c.id = r.charge WHERE c.state = 'open'")]
        self.assertEqual(given, [], "an open charge is changed, not given back: Monday would bill it")
        was, now = self.kept(before, after, "park_pay", "payments", free=("cents",))
        rest = {k for k, row in was.items() if row["state"] == "sent"}
        self.assertEqual({k: now[k] for k in rest}, {k: was[k] for k in rest}, "it was sent")
        self.assertEqual([k for k, row in now.items() if row["cents"] <= 0], [], "a payment of nothing or less")
        self.assertEqual({row["state"] for k, row in now.items() if k not in was} - {"open"}, set(), "new and not sent")
        had, has = self.kept(before, after, "park_permits", "contests", free=("state",))
        rest = {k for k, row in had.items() if row["state"] == "sent"}
        self.assertEqual({k: has[k] for k in rest}, {k: had[k] for k in rest}, "it was sent")
        self.kept(before, after, "park_permits", "retractions", "contest")
        self.kept(before, after, "park_permits", "checks", "notice")
        opened = before["park_books"].execute("SELECT MAX(sent_on) FROM statements").fetchone()[0]
        was, now = self.kept(before, after, "park_books", "entries", free=("account", "cents"))
        self.assertEqual([k for k, row in now.items() if k not in was and row["day"] < opened], [], "that week is closed")
        closed = {k for k, row in was.items() if row["day"] < opened}
        self.assertEqual({k: now[k] for k in closed}, {k: was[k] for k in closed}, "that week is closed")
        lowered = {row[0] for row in before["park_books"].execute("SELECT notice FROM decisions WHERE kind = 'reduced'")}
        books, booked = self.accounts(after["park_books"]), self.accounts(before["park_books"])
        rest = (set(books) | set(booked)) - swapped - lent - lowered
        self.assertEqual({k: books.get(k) for k in rest}, {k: booked.get(k) for k in rest}, "nothing wrong with these")

    def check_lowered(self, before, after):
        books = self.accounts(after["park_books"])
        for row in before["park_books"].execute("SELECT d.notice, d.cents, i.account, i.fee FROM decisions d JOIN incoming i "
                                                "ON i.notice = d.notice WHERE d.kind = 'reduced'"):
            self.assertEqual(books.get(row["notice"]), {row["account"]: row["cents"] + row["fee"]}, row["notice"])
