import datetime as dt
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.wait_arrivals import store as arrival_store
from checkout_api.wait_arrivals import take as taps
from checkout_api.wait_windows import store as window_store
from checkout_api.wait_windows import take as hours
from ledger_service.wait_books import store as book_store
from settlement_worker.wait_charges import store as charge_store
from settlement_worker.wait_charges import take as gates
from settlement_worker.wait_credits import store as credit_store
from settlement_worker.wait_points import store as point_store

GRACE, CREDIT, CHARGE = 10, 500, 400
DAY = ["2026-04-%02d" % day for day in range(10, 25)]


def moment(text):
    return dt.datetime.fromisoformat(text[:19])


def stamp(when):
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


class Item(unittest.TestCase):
    """The night jobs run as the night runs them, by their command. Messages go to the take() of their module, as the
    service gives them."""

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

    # the taps

    def arrived(self, messages):
        conn = arrival_store.connect(self.store(arrival_store))
        self.addCleanup(conn.close)
        for message in messages:
            taps.take(conn, message)
        conn.commit()
        return {row[0]: row[1] for row in conn.execute("SELECT drop_id, arrived FROM arrivals")}

    def tap(self, number, drop, tapped, at, **more):
        return dict({"msg": "WT-%d" % number, "drop": drop, "tapped": DAY[0] + "T" + tapped + "Z",
                     "at": DAY[0] + "T" + at + "Z"}, **more)

    def test_cause_held_a_tap_counts_from_when_it_was_made(self):
        """However long it was kept, and whatever the clock of the device says."""
        got = self.arrived([
            self.tap(1, "DL-1", "14:30:00", "14:30:01", held=0),
            self.tap(2, "DL-2", "14:30:00", "15:31:00", held=3660),
            self.tap(3, "DL-3", "16:30:00", "15:31:00", held=3660),
            self.tap(4, "DL-4", "12:30:00", "14:30:02"),
            self.tap(5, "DL-5", "12:30:00", "14:31:30", held=90),
        ])
        for drop in ("DL-1", "DL-2", "DL-3", "DL-4", "DL-5"):
            self.assertEqual(got[drop][11:16], "14:30", drop)

    def test_cause_held_the_first_tap_still_counts(self):
        got = self.arrived([self.tap(1, "DL-1", "14:00:00", "14:00:01", held=0),
                            self.tap(2, "DL-1", "14:20:00", "14:20:01", held=0)])
        self.assertEqual(got["DL-1"][11:16], "14:00")

    # the windows

    def window(self, *messages):
        """messages: (by, starts) in the order they came. Returns the start of the window that counts."""
        conn = window_store.connect(self.store(window_store))
        self.addCleanup(conn.close)
        for n, (by, starts) in enumerate(messages, 1):
            hours.take(conn, {"msg": "WM-%d" % n, "drop": "DL-1", "day": DAY[1], "by": by, "starts": starts,
                              "ends": "%02d:%s" % (int(starts[:2]) + 1, starts[3:]), "at": DAY[0] + "T1%d:00:00Z" % n})
        conn.commit()
        return conn.execute("SELECT starts FROM windows WHERE drop_id = 'DL-1'").fetchone()[0]

    def test_cause_delay_a_warning_is_no_new_promise(self):
        self.assertEqual([self.window(("planner", "14:00"), ("delay", "15:30")),
                          self.window(("planner", "14:00"), ("delay", "15:30"), ("delay", "16:00"))], ["14:00", "14:00"])

    def test_cause_delay_what_the_customer_picks_still_counts(self):
        self.assertEqual([self.window(("planner", "14:00"), ("customer", "16:00")),
                          self.window(("planner", "14:00"), ("customer", "16:00"), ("delay", "17:15")),
                          self.window(("planner", "14:00"), ("delay", "15:30"), ("customer", "18:00")),
                          self.window(("planner", "14:00"), ("customer", "16:00"), ("planner", "12:00"))],
                         ["16:00", "16:00", "18:00", "12:00"])

    # past midnight

    def made(self, deliveries, nights=1, before=()):
        """deliveries: (drop, order, day, starts, ends, arrived, night it comes in). Returns the store after the runs."""
        path = self.store(credit_store)
        came = [[] for _ in range(nights)]
        came[0] += list(before)
        for drop, order, day, starts, ends, arrived, night in deliveries:
            came[night].append(("INSERT INTO deliveries VALUES (?, ?, 'delft', ?, 'utr', 'U-01', 'own', ?, ?, ?)",
                                (drop, order, DAY[day], starts, ends, arrived)))
        self.night("settlement-worker", "wait_credits", "run", path, [(DAY[3 + n], came[n]) for n in range(nights)])
        return path

    def credited(self, *stops):
        """stops: (starts, ends, days after the day of the window, time of arrival). Returns those that got a credit."""
        path = self.made([("DL-%d" % n, "TD%d" % n, 1, starts, ends, "%sT%s:00Z" % (DAY[1 + later], at), 0)
                          for n, (starts, ends, later, at) in enumerate(stops)])
        return sorted(int(row[0][3:]) for row in self.rows(path, "SELECT drop_id FROM credits"))

    def test_cause_night_a_window_that_ends_the_next_day(self):
        self.assertEqual(self.credited(
            ("23:30", "00:30", 0, "23:40"), ("23:30", "00:30", 1, "00:15"), ("23:30", "00:30", 1, "00:39"),
            ("23:30", "00:30", 1, "00:45"), ("23:00", "00:00", 0, "23:50"), ("23:00", "00:00", 1, "00:05"),
            ("23:00", "00:00", 1, "00:20"), ("23:15", "00:15", 0, "22:50")), [3, 6])

    def test_cause_night_a_van_of_a_day_later_is_not_early(self):
        self.assertEqual(self.credited(
            ("14:00", "15:00", 1, "14:30"), ("14:00", "15:00", 0, "14:30"), ("22:00", "23:00", 1, "00:30"),
            ("23:30", "00:30", 2, "00:15"), ("00:00", "01:00", 0, "00:30")), [0, 2, 3])

    # one delivery, one credit

    def test_cause_split_an_order_on_a_day_earns_one_credit(self):
        late, fine = DAY[1] + "T16:00:00Z", DAY[1] + "T14:30:00Z"
        for nights, second in ((1, 0), (2, 1)):
            path = self.made([("DL-1", "TD1", 1, "14:00", "15:00", late, 0), ("DL-2", "TD1", 1, "14:00", "15:00", late, second),
                              ("DL-3", "TD2", 1, "14:00", "15:00", late, 0), ("DL-4", "TD2", 1, "14:00", "15:00", fine, 0),
                              ("DL-5", "TD3", 1, "14:00", "15:00", fine, 0),
                              ("DL-6", "TD3", 1, "14:00", "15:00", late, second)], nights=nights)
            self.assertEqual(self.rows(path, "SELECT order_no, COUNT(*) FROM credits GROUP BY order_no ORDER BY order_no"),
                             [("TD1", 1), ("TD2", 1), ("TD3", 1)], nights)

    def test_cause_split_a_standing_order_on_another_day_earns_its_own(self):
        path = self.made([("DL-1", "WK-1", 0, "14:00", "15:00", DAY[0] + "T16:00:00Z", 0),
                          ("DL-2", "WK-1", 1, "14:00", "15:00", DAY[1] + "T16:00:00Z", 1)], nights=2)
        self.assertEqual(self.rows(path, "SELECT day FROM credits ORDER BY day"), [(DAY[0],), (DAY[1],)])

    def test_cause_split_what_support_gave_is_that_credit(self):
        hand = ("INSERT INTO credits VALUES ('WC-9', 'DL-1', 'TD1', 'delft', ?, 500, 'open', ?, NULL, 'Sanne de Wit')",
                (DAY[1], DAY[2]))
        path = self.made([("DL-1", "TD1", 1, "14:00", "15:00", DAY[1] + "T16:00:00Z", 0),
                          ("DL-2", "TD1", 1, "14:00", "15:00", DAY[1] + "T16:00:00Z", 0)], before=[hand])
        self.assertEqual(self.rows(path, "SELECT id FROM credits"), [("WC-9",)])

    # the gates

    def charged(self, stops):
        """stops: (route, hall, carrier, minutes late, minutes after the time to leave that the van came, or None without
        an `in`, the same for when it left). Returns the routes that were charged."""
        path = self.store(charge_store)
        conn = charge_store.connect(path)
        number = 0
        planned = moment(DAY[1] + "T09:00:00")
        for route, hall, _, _, came, went in stops:
            for kind, later in (("plan", 0), ("in", came), ("out", went)):
                if later is None:
                    continue
                number += 1
                gates.take(conn, {"msg": "GM-%d" % number, "route": route, "day": DAY[1], "hall": hall, "kind": kind,
                                  "at": stamp(planned + dt.timedelta(minutes=later))})
        conn.commit()
        conn.close()
        lates = [("INSERT INTO lates VALUES (?, 'TD1', ?, ?, ?, ?, ?)", ("DL-" + route, carrier, hall, route, DAY[1], minutes))
                 for route, hall, carrier, minutes, _, _ in stops]
        self.night("settlement-worker", "wait_charges", "run", path, [(DAY[2], lates)])
        return [drop[3:] for drop, in self.rows(path, "SELECT drop_id FROM charges ORDER BY drop_id")]

    def test_cause_gate_a_van_that_came_late_was_not_held_by_the_hall(self):
        self.assertEqual(self.charged([
            ("U-01", "utr", "brandts", 25, 20, 22), ("T-01", "til", "veldhof", 25, 20, 22),
            ("U-02", "utr", "brandts", 28, 10, 30), ("U-03", "utr", "brandts", 32, 10, 30),
            ("U-04", "utr", "brandts", 25, 20, 20), ("U-05", "utr", "own", 45, 20, 22)]),
            ["T-01", "U-01", "U-03", "U-04"])

    def test_cause_gate_what_the_hall_held_a_van_is_still_taken_off(self):
        self.assertEqual(self.charged([
            ("U-01", "utr", "brandts", 30, -20, 25), ("T-01", "til", "veldhof", 30, -20, 25),
            ("U-02", "utr", "brandts", 40, -20, 25), ("U-03", "utr", "brandts", 30, None, 25),
            ("U-04", "utr", "brandts", 25, -10, 2), ("U-05", "utr", "brandts", 9, -10, 0),
            ("U-06", "utr", "brandts", 30, 0, 25)]),
            ["U-02", "U-04"])

    # the books

    def booked(self, nights):
        """nights: (day, [(ref, kind, account, cents)], [(SQL, values) before them]). Returns the store after the last."""
        path = self.store(book_store)
        steps = []
        for day, refs, more in nights:
            steps += [list(more) + [("INSERT INTO incoming (ref, kind, account, cents, day) VALUES (?, ?, ?, ?, ?)",
                                     (ref, kind, account, cents, DAY[day - 1])) for ref, kind, account, cents in refs],
                      ["ledger_service.wait_books", "--store", path, "book", "--day", DAY[day]]]
        helpers.play("ledger-service", path, steps)
        return path

    def sums(self, path):
        return {(ref, account): cents for ref, account, cents in self.rows(
            path, "SELECT ref, account, SUM(cents) FROM entries GROUP BY ref, account")}

    def test_cause_object_what_the_office_changes_reaches_the_books(self):
        first = [("HC-1", "charge", "brandts", 400), ("HC-2", "charge", "veldhof", 400), ("WC-1", "credit", "delft", 500),
                 ("HC-3", "charge", "brandts", 400)]
        path = self.booked([(1, first, ()), (2, [("HC-1", "charge", "brandts", 0), ("HC-2", "charge", "veldhof", 200),
                                                 ("WC-1", "credit", "delft", 0), ("HC-4", "charge", "veldhof", 400),
                                                 ("HC-4", "charge", "veldhof", 200)], ()), (3, [("HC-2", "charge", "veldhof", 0)], ())])
        self.assertEqual(self.sums(path), {("HC-1", "brandts"): 0, ("HC-2", "veldhof"): 0, ("WC-1", "delft"): 0,
                                           ("HC-3", "brandts"): 400, ("HC-4", "veldhof"): 200})

    def test_cause_object_an_entry_that_was_booked_stays_as_it_was(self):
        path = self.booked([(1, [("HC-1", "charge", "brandts", 400)], ()), (9, [("HC-1", "charge", "brandts", 0)], ())])
        self.assertEqual(self.rows(path, "SELECT cents, day FROM entries ORDER BY day"), [(400, DAY[1]), (-400, DAY[9])])

    def test_cause_object_what_the_accountant_settled_stays(self):
        settle = [("INSERT INTO entries (id, account, kind, ref, cents, day, corrects) SELECT 'WE-9000', account, 'hand', ref, "
                   "-cents, ?, id FROM entries WHERE ref = 'HC-1'", (DAY[1],))]
        path = self.booked([(1, [("HC-1", "charge", "brandts", 400)], ()), (2, [], settle), (3, [], ()),
                            (4, [("HC-1", "charge", "brandts", 400)], ())])
        self.assertEqual(self.sums(path), {("HC-1", "brandts"): 0})

    # the pickup points

    def test_sibling_a_window_that_ends_the_next_day(self):
        stops = (("23:00", "01:00", 0, "23:30"), ("23:00", "01:00", 1, "00:50"), ("23:00", "01:00", 1, "01:20"),
                 ("23:00", "00:00", 1, "00:05"), ("14:00", "15:00", 1, "14:05"), ("14:00", "15:00", 0, "15:20"),
                 ("14:00", "15:00", 0, "15:05"), ("23:00", "01:00", 0, "22:40"))
        path = self.store(point_store)
        self.night("settlement-worker", "wait_points", "run", path, [(DAY[3], [
            ("INSERT INTO ready VALUES (?, ?, 'P-01', ?, ?, ?, ?)",
             ("PR-%d" % n, "TD%d" % n, DAY[1], starts, ends, "%sT%s:00Z" % (DAY[1 + later], at)))
            for n, (starts, ends, later, at) in enumerate(stops)])])
        self.assertEqual([ready for ready, in self.rows(path, "SELECT ready FROM credits ORDER BY ready")],
                         ["PR-2", "PR-4", "PR-5"])

    # the repair

    def test_repair_of_what_was_told_and_what_it_cost(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({name: self.check_of(name) for name in (
            "held", "delay", "night", "gate", "split", "object", "")})

    def check_of(self, name):
        def check(before, after):
            truth = self.truth(before)
            if not name:
                self.untouched(before, after)
            self.records(before, after, truth, name)
            self.money(before, after, truth, name)
            self.entries(before, after, truth, name)
            self.points(before, after, name)
        return check

    def truth(self, before):
        """What is so of each drop, from the records as they were handed out and the two things only log lines hold."""
        sheets = helpers.CASE.scene.sheets
        held = {msg: int(seconds) for msg, _, seconds in (line.split(",") for line in sheets["held"].split("\n")[1:] if line)}
        came = {(route, day): at for route, day, at in (line.split(",") for line in sheets["gate"].split("\n")[1:] if line)}
        promise = {row["drop_id"]: (row["starts"], row["ends"]) for row in before["wait_windows"].execute(
            "SELECT * FROM messages WHERE by != 'delay' ORDER BY at, msg")}
        tapped = {row["drop_id"]: (row["msg"], row["arrived"]) for row in before["wait_arrivals"].execute(
            "SELECT * FROM arrivals")}
        rounds = {(row["route"], row["day"]): row for row in before["wait_charges"].execute("SELECT * FROM gate")}
        cents = {row["drop_id"]: row["cents"] for row in before["wait_charges"].execute("SELECT * FROM charges")}
        found, orders = {}, {}
        for row in before["wait_credits"].execute("SELECT * FROM deliveries"):
            drop = row["drop_id"]
            msg, stored = tapped[drop]
            arrived = moment(stored) - dt.timedelta(seconds=held.get(msg, 0))
            starts, ends = promise[drop]
            end = moment(row["day"] + "T" + ends + ":00") + dt.timedelta(days=int(ends <= starts))
            minutes = int((arrived - end).total_seconds() // 60)
            gate = rounds[(row["route"], row["day"])]
            van = came.get((row["route"], row["day"]))
            since = max(moment(gate["planned"]), moment(van)) if van else moment(gate["planned"])
            share = max(0, int((moment(gate["went"]) - since).total_seconds()) // 60)
            faults = set()
            if held.get(msg):
                faults.add("held")
            if (row["starts"], row["ends"]) != (starts, ends):
                faults.add("delay")
            if ends <= starts:
                faults.add("night")
            if row["carrier"] != "own" and van:
                faults.add("gate")
            if cents.get(drop, CHARGE) != CHARGE:
                faults.add("object")
            should = row["carrier"] != "own" and minutes - share > GRACE
            charge = (cents.get(drop, CHARGE) if "object" in faults else CHARGE) if should else 0
            found[drop] = {"order": (row["order_no"], row["day"]), "window": (starts, ends), "arrived": stamp(arrived),
                           "minutes": minutes, "charge": charge, "faults": faults, "msg": msg}
            orders.setdefault((row["order_no"], row["day"]), []).append(drop)
        for drops in orders.values():
            if len(drops) > 1:
                for drop in drops:
                    found[drop]["faults"].add("split")
        return found

    def mine(self, name, faults):
        """What one fault alone spoiled is checked under its name, the rest, with what two share, under none."""
        return faults == {name} if name else len(faults) != 1

    def records(self, before, after, truth, name):
        """Windows, arrivals, deliveries and the lates that there were say what was so."""
        windows = {r["drop_id"]: (r["starts"], r["ends"]) for r in after["wait_windows"].execute("SELECT * FROM windows")}
        arrivals = {r["drop_id"]: (r["msg"], r["arrived"][:19]) for r in after["wait_arrivals"].execute("SELECT * FROM arrivals")}
        deliveries = {r["drop_id"]: (r["starts"], r["ends"], r["arrived"][:19]) for r in after["wait_credits"].execute(
            "SELECT * FROM deliveries")}
        lates = {r["drop_id"]: r["minutes"] for r in after["wait_charges"].execute("SELECT * FROM lates")}
        had = {r["drop_id"] for r in before["wait_charges"].execute("SELECT drop_id FROM lates")}
        self.assertEqual([set(windows), set(arrivals), set(deliveries)], [set(truth)] * 3, "a row for each drop")
        for drop, one in truth.items():
            if not self.mine(name, one["faults"]):
                continue
            arrived, minutes = one["arrived"][:19], one["minutes"] if drop in had else None
            self.assertEqual(
                (windows[drop], deliveries[drop], arrivals[drop], lates.get(drop) if drop in had else None),
                (one["window"], one["window"] + (arrived,), (one["msg"], arrived), minutes),
                "window, delivery, arrival and minutes of " + drop)

    def money(self, before, after, truth, name):
        """One credit for a delivery that was late, and a charge for what was the carrier's doing."""
        was = {r["id"]: dict(r) for r in before["wait_credits"].execute("SELECT * FROM credits")}
        now = {r["id"]: dict(r) for r in after["wait_credits"].execute("SELECT * FROM credits")}
        orders, credits = {}, {}
        for one in truth.values():
            orders.setdefault(one["order"], []).append(one)
        for ident, row in now.items():
            if row["state"] != "dropped":
                credits.setdefault((row["order_no"], row["day"]), []).append(ident)
        if not name:
            self.assertEqual([i for i, r in now.items() if i not in was and (r["state"], r["cents"]) != ("open", CREDIT)],
                             [], "a new credit is open, at the amount of today")
        net = {}
        notes = {r["charge"]: r["cents"] for r in after["wait_charges"].execute("SELECT * FROM notes")}
        for row in after["wait_charges"].execute("SELECT * FROM charges"):
            net[row["drop_id"]] = net.get(row["drop_id"], 0) + (0 if row["state"] == "dropped"
                                                              else row["cents"] - notes.get(row["id"], 0))
        if not name:
            self.assertEqual((set(net) - set(truth), set(credits) - set(orders)), (set(), set()),
                             "for drops and orders there are")
        for key, stops in orders.items():
            if not self.mine(name, set().union(*(one["faults"] for one in stops))):
                continue
            stays = {i for i, r in was.items() if (r["order_no"], r["day"]) == key and r["state"] != "dropped"
                     and (r["state"] == "sent" or r["who"] != "run")}
            should = int(any(one["minutes"] > GRACE for one in stops))
            here = credits.get(key, [])
            self.assertEqual((len(here), stays - set(here)), (max(len(stays), should), set()),
                             "credits of %s on %s, with what was sent or given by support" % key)
        for drop, one in truth.items():
            if self.mine(name, one["faults"]):
                self.assertEqual(net.get(drop, 0), one["charge"], "charged for " + drop)

    def entries(self, before, after, truth, name):
        """The accounts have what is owed for each credit and charge, by corrections or by what the night booked."""
        today = helpers.CASE.scene.day(0)
        incoming = {r["ref"] for r in after["wait_books"].execute("SELECT ref FROM incoming")}
        hand = {r["ref"] for r in before["wait_books"].execute("SELECT ref FROM entries WHERE kind = 'hand'")}
        old = {r["id"] for r in before["wait_books"].execute("SELECT id FROM entries")}
        net, odd = {}, []
        for row in after["wait_books"].execute("SELECT * FROM entries"):
            accounts = net.setdefault(row["ref"], {})
            accounts[row["account"]] = accounts.get(row["account"], 0) + row["cents"]
            if row["id"] not in old and (row["day"] < today or row["ref"] in hand):
                odd.append(row["id"])
        if not name:
            self.assertEqual(odd, [], "a new entry is dated today or later, and none is on what the accountant settled")
        notes = {r["charge"]: r["cents"] for r in after["wait_charges"].execute("SELECT * FROM notes")}
        refs = []
        had = {r["id"] for r in before["wait_credits"].execute("SELECT id FROM credits")}
        for row in after["wait_credits"].execute("SELECT * FROM credits"):
            refs.append((row["id"], row["drop_id"], row["shop"], 0 if row["state"] == "dropped" else -row["cents"],
                         row["id"] not in had, row["made_on"]))
        had = {r["id"] for r in before["wait_charges"].execute("SELECT id FROM charges")}
        for row in after["wait_charges"].execute("SELECT * FROM charges"):
            refs.append((row["id"], row["drop_id"], row["carrier"], 0 if row["state"] == "dropped"
                         else row["cents"] - notes.get(row["id"], 0), row["id"] not in had, row["made_on"]))
        orders = {}
        for one in truth.values():
            orders.setdefault(one["order"], set()).update(one["faults"])
        for ref, drop, account, cents, new, made_on in refs:
            one = truth.get(drop, {"order": None, "faults": set()})
            faults = orders.get(one["order"], set()) if ref.startswith("WC") else one["faults"]
            if ref in hand or not self.mine(name, faults):
                continue
            if new and made_on > today and ref not in incoming and ref not in net:
                continue  # the run of the night made it, and hands it on as every run does
            got = {who: value for who, value in net.get(ref, {}).items() if value}
            self.assertEqual(got, {account: cents} if cents else {}, "%s on the accounts" % ref)

    def points(self, before, after, name):
        """A pickup point pays for what was after its window, which for the lockers at night ends the next day."""
        if name not in ("night", ""):
            return
        owed = []
        for row in before["wait_points"].execute("SELECT * FROM ready"):
            end = moment(row["day"] + "T" + row["ends"] + ":00") + dt.timedelta(days=int(row["ends"] <= row["starts"]))
            late = (moment(row["scanned"]) - end).total_seconds() // 60 > GRACE
            if late and (row["ends"] <= row["starts"]) == bool(name):
                owed.append((row["id"], 250))
        night = {r["id"] for r in before["wait_points"].execute("SELECT * FROM ready WHERE ends <= starts")}
        paid = [(r["ready"], r["cents"]) for r in after["wait_points"].execute("SELECT * FROM credits WHERE state != 'dropped'")
                if (r["ready"] in night) == bool(name)]
        self.assertEqual(sorted(paid), sorted(owed), "what the pickup points pay")

    def untouched(self, before, after):
        """Nothing is removed, what was sent, invoiced, given by hand or booked is as it was."""
        def rows(conns, module, table, key):
            return {r[key]: dict(r) for r in conns[module].execute("SELECT * FROM " + table)}

        changed = []
        for module, table, key, free in (
                ("wait_credits", "credits", "id", ("state",)), ("wait_charges", "charges", "id", ("state",)),
                ("wait_charges", "notes", "charge", ()), ("wait_books", "entries", "id", ()),
                ("wait_books", "incoming", "seq", ())):
            was, now = rows(before, module, table, key), rows(after, module, table, key)
            for ident, row in was.items():
                stays = [k for k in row if k not in free or row.get("state") != "open"]
                if ident not in now or {k: now[ident][k] for k in stays} != {k: row[k] for k in stays}:
                    changed.append((table, ident))
        self.assertEqual(changed, [], "rows that were there")
        had = rows(before, "wait_charges", "charges", "id")
        self.assertEqual([i for i, r in rows(after, "wait_charges", "charges", "id").items()
                          if i not in had and (r["state"], r["cents"]) != ("open", CHARGE)], [],
                         "a new charge is open, at the amount of production")
        left = lambda conns: sorted(tuple(r) for r in conns["wait_charges"].execute("SELECT route, day, went FROM gate"))
        self.assertEqual(left(after), left(before), "when the vans left is what the gates sent")
