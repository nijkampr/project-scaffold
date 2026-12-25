import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.route_plans import store as plan_store
from checkout_api.route_visits import store as visit_store
from ledger_service.route_costs import store as cost_store
from ledger_service.route_green import store as green_store
from settlement_worker.route_pay import store as pay_store
from settlement_worker.route_waits import store as wait_store

DAY, NEXT = "2026-04-13", "2026-04-14"  # a Monday and the day after
RATES = {"route_pay:stop_cents": 100, "route_pay:km_cents": 10, "route_pay:km_cents_new": 20,
         "route_pay:km_new_from": "2026-04-14"}


class Item(unittest.TestCase):
    """The jobs run as they run at night, by their command. What a function in them is called or takes is up to whoever puts
    it right."""

    def store(self, module, rows=()):
        """The path of a new store with these rows: [(table, [values, ...])]."""
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        conn = module.connect(path)
        with conn:
            for table, found in rows:
                for row in found:
                    conn.execute("INSERT INTO %s VALUES (%s)" % (table, ", ".join("?" * len(row))), row)
        conn.close()
        return path

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def words(self, repo, module, path, *command):
        return ["%s.%s" % (repo.replace("-", "_"), module), "--store", path] + list(command)

    def taken(self, path, messages):
        """messages: (msg, van, stop, result, at), sent in as one batch."""
        batch = os.path.join(os.path.dirname(path), "batch-%s.jsonl" % messages[0][0])
        with open(batch, "w", encoding="utf-8") as handle:
            for message in messages:
                handle.write(json.dumps(dict(zip(("msg", "van", "stop", "result", "at"), message))) + "\n")
        return self.words("checkout-api", "route_visits", path, "take", "--file", batch)

    def test_cause_van_a_box_taken_over_by_another_van(self):
        path = self.store(visit_store, [("rounds", [
            ("RD-0", "2026-04-12", "VN-02", "09:30"), ("RD-1", DAY, "VN-01", "09:30"), ("RD-2", DAY, "VN-02", "09:30"),
            ("RD-3", DAY, "VN-02", "15:30"), ("RD-4", DAY, "VN-01", "15:30")]), ("stops", [
                ("SP-%d" % n, round_id, "TV%d" % n, "open") for n, round_id in enumerate(
                    ("RD-1", "RD-1", "RD-3", "RD-1", "RD-4", "RD-2", "RD-1"), 1)])])
        said = [("m-1", "VN-02", "SP-1", "delivered", DAY + "T10:00:00Z"),  # the other van, in the morning
                ("m-2", "VN-02", "SP-2", "delivered", DAY + "T16:00:00Z"),  # the other van, in the afternoon
                ("m-3", "VN-02", "SP-3", "delivered", DAY + "T16:10:00Z"),  # its own box, second round
                ("m-4", "VN-01", "SP-4", "delivered", DAY + "T15:45:00Z"),  # its own box of the morning, late
                ("m-5", "VN-01", "SP-5", "delivered", DAY + "T17:00:00Z"),
                ("m-6", "VN-02", "SP-6", "delivered", DAY + "T09:50:00Z"),
                ("m-7", "VN-09", "SP-7", "delivered", DAY + "T12:00:00Z")]  # a van with no round of its own
        helpers.play("checkout-api", path, [self.taken(path, said)])
        self.assertEqual(dict(self.rows(path, "SELECT msg, round FROM visits")), {
            "m-1": "RD-2", "m-2": "RD-3", "m-3": "RD-3", "m-4": "RD-1", "m-5": "RD-4", "m-6": "RD-2", "m-7": "RD-1"})

    def test_cause_resend_a_message_that_is_sent_again_is_one_ring(self):
        path = self.store(visit_store, [("rounds", [("RD-1", DAY, "VN-01", "09:30"), ("RD-2", NEXT, "VN-01", "09:30")]),
                                        ("stops", [("SP-1", "RD-1", "TV1", "open"), ("SP-2", "RD-1", "TV2", "open"),
                                                   ("SP-3", "RD-2", "TV2", "open"), ("SP-4", "RD-1", "TV3", "open"),
                                                   ("SP-5", "RD-1", "TV4", "open")])])
        again = lambda day: self.words("checkout-api", "route_visits", path, "again", "--day", day)
        first = [("m-1", "VN-01", "SP-1", "nobody", DAY + "T10:00:00Z"),
                 ("m-2", "VN-01", "SP-2", "nobody", DAY + "T10:20:00Z"),
                 ("m-3", "VN-01", "SP-4", "nobody", DAY + "T11:00:00Z"),  # two orders behind one door
                 ("m-4", "VN-01", "SP-5", "nobody", DAY + "T11:00:00Z"),
                 ("m-5", "VN-01", "SP-1", "nobody", DAY + "T10:00:00Z")]
        later = [("m-6", "VN-01", "SP-1", "nobody", DAY + "T10:00:00Z")]
        second = [("m-7", "VN-01", "SP-3", "nobody", NEXT + "T10:00:00Z")]
        helpers.play("checkout-api", path, [self.taken(path, first), self.taken(path, later), again(DAY),
                                            self.taken(path, second), again(NEXT)])
        self.assertEqual(dict(self.rows(path, "SELECT stop, kind FROM follow_ups")), {
            "SP-1": "again", "SP-2": "again", "SP-3": "back", "SP-4": "again", "SP-5": "again"})

    def breaks_of(self, path, day):
        """{driver: (number of breaks, the longest he drives without one)} of a day."""
        breaks = dict(self.rows(path, "SELECT round, after_seq FROM breaks"))
        found = {}
        for round_id, driver in self.rows(path, "SELECT id, driver FROM rounds WHERE day = '%s' ORDER BY leaves" % day):
            number, longest, now = found.get(driver, (0, 0, 0))
            if breaks.get(round_id) == 0:
                number, now = number + 1, 0
            for seq, leg in self.rows(path, "SELECT seq, leg_minutes FROM stops WHERE round = '%s' ORDER BY seq" % round_id):
                now += leg
                longest = max(longest, now)
                if breaks.get(round_id) == seq:
                    number, now = number + 1, 0
            found[driver] = (number, longest, now)
        return {driver: (number, longest) for driver, (number, longest, _) in found.items()}

    def test_cause_break_what_a_driver_drives_in_a_day(self):
        rounds, stops = [], []

        def drive(ident, day, driver, leaves, legs):
            rounds.append((ident, day, "VN-01", driver, leaves))
            stops.extend(("%s-%d" % (ident, n), ident, n, "TV1", "delft", leg) for n, leg in enumerate(legs, 1))

        drive("RD-9", DAY, "DR-1", "09:30", [90, 90, 20])  # two rounds, neither too long by itself
        drive("RD-1", DAY, "DR-1", "15:30", [40, 40, 40])
        drive("RD-2", DAY, "DR-2", "09:30", [100, 100, 100])  # one round that is too long
        drive("RD-3", DAY, "DR-3", "09:30", [90, 90])
        drive("RD-4", DAY, "DR-3", "15:30", [45, 45])  # together 270: allowed
        drive("RD-5", DAY, "DR-4", "09:30", [140, 135, 5])  # the first is too long by itself
        drive("RD-6", DAY, "DR-4", "15:30", [50, 50])
        drive("RD-7", NEXT, "DR-5", "09:30", [100, 100])
        drive("RD-8", DAY, "DR-5", "09:30", [100, 100])
        path = self.store(plan_store, [("rounds", rounds), ("stops", stops)])
        night = self.words("checkout-api", "route_plans", path, "breaks", "--day", DAY)
        helpers.play("checkout-api", path, [night, night])
        found = self.breaks_of(path, DAY)
        self.assertEqual({driver: (number, longest <= 270) for driver, (number, longest) in found.items()}, {
            "DR-1": (1, True), "DR-2": (1, True), "DR-3": (0, True), "DR-4": (1, True), "DR-5": (0, True)})

    def test_cause_km_what_the_office_sends_is_what_is_paid(self):
        rounds = [("RD-%d" % n, DAY, "VN-01") for n in range(1, 7)] + [("RD-7", NEXT, "VN-01")]
        path = self.store(pay_store, [("vans", [("VN-01", "maasvracht")]), ("rounds", rounds), ("visits", [
            ("m-%d" % n, "SP-%d" % n, "RD-%d" % n, "delivered", DAY + "T10:00:00Z") for n in range(1, 8)])])
        words = lambda command, day: self.words("settlement-worker", "route_pay", path, command, "--day", day)

        def read(*found):
            return [("INSERT INTO readings VALUES (?, ?, ?, ?, ?)", ("KM-%s-%s" % (n, at), "RD-%d" % n, km, source, at))
                    for n, km, source, at in found]

        steps = [read((1, 30, "van", "1"), (1, 33, "van", "2"), (2, 30, "van", "1"), (2, 42, "office", "2"),
                      (3, 30, "van", "1"), (4, 30, "van", "1"), (5, 30, "van", "1"), (6, 30, "van", "1"), (7, 30, "van", "1")),
                 words("run", "2026-04-15"),
                 read((3, 40, "office", "3")), words("run", "2026-04-16"),  # the line is still open
                 words("send", "2026-04-21"),
                 [("INSERT INTO by_hand VALUES ('RD-6', 50, 'x', '2026-04-22')", ())],
                 read((3, 45, "office", "5"), (4, 25, "office", "3"), (5, 50, "office", "3"), (6, 35, "office", "3"),
                      (7, 31, "office", "3"), (5, 34, "van", "4")),
                 words("run", "2026-04-23"),
                 read((5, 38, "office", "6")), words("run", "2026-04-24"), words("run", "2026-04-25")]
        helpers.play("settlement-worker", path, steps, RATES)
        total = dict(self.rows(path, "SELECT round, SUM(cents) FROM lines GROUP BY round"))
        self.assertEqual(total, {"RD-1": 400, "RD-2": 520, "RD-3": 550, "RD-4": 350, "RD-5": 480, "RD-6": 400,
                                 "RD-7": 720})

    def test_cause_shared_every_shop_pays_for_its_own_stops(self):
        path = self.store(cost_store, [("loads", [
            ("RD-1", "delft", 5), ("RD-1", "breda", 3), ("RD-1", "assen", 2), ("RD-2", "venlo", 4), ("RD-2", "assen", 2),
            ("RD-2", "gouda", 1), ("RD-3", "zwolle", 9)])])
        came = [("INSERT INTO incoming VALUES (?, ?, ?, '2026-04-13')", row) for row in (
            ("PL-1", "RD-1", 2000), ("PL-2", "RD-2", 1003), ("PL-3", "RD-3", 1450), ("PL-4", "RD-1", -500))]
        night = self.words("ledger-service", "route_costs", path, "book", "--day", NEXT)
        helpers.play("ledger-service", path, [came, night, night])
        found = {}
        for ref, shop, cents in self.rows(path, "SELECT ref, shop, SUM(cents) FROM entries GROUP BY ref, shop"):
            found.setdefault(ref, {})[shop] = cents
        self.shared(found, {"PL-1": (2000, "RD-1"), "PL-2": (1003, "RD-2"), "PL-3": (1450, "RD-3"), "PL-4": (-500, "RD-1")},
                    {"RD-1": {"delft": 5, "breda": 3, "assen": 2}, "RD-2": {"venlo": 4, "assen": 2, "gouda": 1},
                     "RD-3": {"zwolle": 9}})

    def shared(self, found, lines, loads):
        """found: {ref: {shop: cents}}. Each line is on the accounts in full, each shop within the cents of rounding of its stops."""
        for ref, (cents, round_id) in lines.items():
            stops = loads[round_id]
            got = {shop: value for shop, value in found.get(ref, {}).items() if value}
            off = {shop: got.get(shop, 0) for shop in set(stops) | set(got)
                   if abs(got.get(shop, 0) - cents * stops.get(shop, 0) / sum(stops.values())) >= 2}
            self.assertEqual((sum(got.values()), off), (cents, {}), ref)

    def test_sibling_a_waiting_time_the_office_corrects(self):
        path = self.store(wait_store, [("vans", [("VN-01", "maasvracht")]),
                                       ("rounds", [("RD-%d" % n, DAY, "VN-01") for n in range(1, 7)])])
        night = lambda day: self.words("settlement-worker", "route_waits", path, "pay", "--day", day)

        def said(*found):
            return [("INSERT INTO waits VALUES (?, ?, ?, ?, ?)", ("WT-%s-%s" % (n, at), "RD-%d" % n, minutes, source, at))
                    for n, minutes, source, at in found]

        steps = [said((1, 25, "van", "1"), (1, 33, "van", "2"), (2, 25, "van", "1"), (2, 40, "office", "2"),
                      (3, 25, "van", "1"), (4, 25, "van", "1"), (5, 5, "van", "1"), (6, 25, "van", "1")),
                 night(NEXT),
                 said((3, 45, "office", "3"), (4, 3, "office", "3"), (5, 30, "office", "3"), (6, 20, "office", "3")),
                 night("2026-04-15"), said((6, 22, "office", "4"), (3, 2, "van", "5")), night("2026-04-16"),
                 night("2026-04-17")]
        helpers.play("settlement-worker", path, steps, {"route_waits:free_minutes": 10, "route_waits:minute_cents": 10})
        total = dict(self.rows(path, "SELECT round, SUM(cents) FROM lines GROUP BY round"))
        self.assertEqual(total, {"RD-1": 150, "RD-2": 300, "RD-3": 350, "RD-4": 0, "RD-5": 200, "RD-6": 120})
        self.assertEqual(self.rows(path, "SELECT cents FROM lines WHERE round = 'RD-4' ORDER BY cents"), [(-150,), (150,)],
                         "a line that was made stays as it was")

    def test_sibling_the_figures_keep_the_first_reading(self):
        path = self.store(green_store, [("readings", [
            ("KM-1", "RD-1", 30, "van", "1"), ("KM-2", "RD-1", 34, "van", "2"), ("KM-3", "RD-1", 50, "office", "3")])])
        helpers.play("ledger-service", path, [self.words("ledger-service", "route_green", path, "count", "--day", DAY)])
        self.assertEqual(self.rows(path, "SELECT round, km FROM driven"), [("RD-1", 30)])

    def test_repair_of_the_records(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({"": self.check_kept, "van": self.check_van, "resend": self.check_resend,
                               "break": self.check_break, "km": self.check_km, "shared": self.check_shared})

    def all_of(self, conns, module, table):
        return [dict(row) for row in conns[module].execute("SELECT * FROM " + table)]

    def keyed(self, conns, module, table, *key):
        return {tuple(row[k] for k in key): row for row in self.all_of(conns, module, table)}

    def check_kept(self, before, after):
        for module, table, key in (("route_visits", "visits", "msg"), ("route_visits", "follow_ups", "stop"),
                                   ("route_pay", "visits", "msg"), ("route_returns", "charges", "id"),
                                   ("route_costs", "incoming", "ref"), ("route_costs", "entries", "id"),
                                   ("route_pay", "lines", "id")):
            was, now = self.keyed(before, module, table, key), self.keyed(after, module, table, key)
            self.assertEqual(set(was) - set(now), set(), "%s.%s: a row is gone" % (module, table))
        for module, table, key in (("route_plans", "breaks", ("round",)), ("route_plans", "rest_owed", ("driver", "day")),
                                   ("route_returns", "repayments", ("charge",))):
            was, now = self.keyed(before, module, table, *key), self.keyed(after, module, table, *key)
            self.assertEqual({k: now.get(k) for k in was}, was, "%s.%s: what was there has changed" % (module, table))
        was, now = self.keyed(before, "route_pay", "lines", "id"), self.keyed(after, "route_pay", "lines", "id")
        sent = {k: row for k, row in was.items() if row["state"] == "sent"}
        self.assertEqual({k: now.get(k, row) for k, row in sent.items()}, sent, "it was sent")

    def check_van(self, before, after):
        sheet = helpers.CASE.scene.sheets["rung"].split("\n")[1:]
        rung = dict(line.split(",") for line in sheet if line)
        for module in ("route_visits", "route_pay"):
            was = {row["msg"]: row["round"] for row in self.all_of(before, module, "visits")}
            now = {row["msg"]: row["round"] for row in self.all_of(after, module, "visits")}
            self.assertEqual({m: r for m, r in now.items() if m in was}, dict(was, **rung), module)
        touched = {row["round"] for row in self.all_of(before, "route_pay", "visits") if row["msg"] in rung} | set(rung.values())
        office = {row["round"] for row in self.all_of(before, "route_pay", "readings") if row["source"] == "office"}
        self.paid(before, after, touched - office, rung)

    def paid(self, before, after, rounds, rung):
        """Each of these rounds is paid for the stops it rang at and the kilometres that count, once."""
        readings, stops, total = {}, {}, {}
        for row in sorted(self.all_of(before, "route_pay", "readings"), key=lambda r: (r["at"], r["id"])):
            if row["source"] == "office" or row["round"] not in readings:
                readings[row["round"]] = row
        for row in self.all_of(before, "route_pay", "visits"):
            stops.setdefault(rung.get(row["msg"], row["round"]), set()).add(row["stop"])
        for row in self.all_of(after, "route_pay", "lines") + self.all_of(before, "route_pay", "by_hand"):
            total[row["round"]] = total.get(row["round"], 0) + row["cents"]
        day_of = {row["id"]: row["day"] for row in self.all_of(before, "route_pay", "rounds")}
        new_rate = helpers.CASE.scene.day(-4)
        due = {one: len(stops.get(one, ())) * 145 + readings[one]["km"] * (42 if day_of[one] >= new_rate else 38)
               for one in rounds if one in readings}
        self.assertEqual({one: total.get(one, 0) for one in due}, due)

    def check_km(self, before, after):
        sheet = helpers.CASE.scene.sheets["rung"].split("\n")[1:]
        rung = dict(line.split(",") for line in sheet if line)
        moved = {row["round"] for row in self.all_of(before, "route_pay", "visits") if row["msg"] in rung} | set(rung.values())
        self.paid(before, after, {row["round"] for row in self.all_of(before, "route_pay", "readings")} - moved, {})

    def check_resend(self, before, after):
        scene = helpers.CASE.scene
        stops = self.keyed(before, "route_visits", "stops", "id")
        tried = {}
        for row in self.all_of(before, "route_visits", "visits"):
            if row["result"] == "nobody":
                tried.setdefault(stops[(row["stop"],)]["order_no"], set()).add(row["stop"])
        settled = {row["order_no"] for row in self.all_of(before, "route_visits", "settled")}
        was = self.keyed(before, "route_visits", "follow_ups", "stop")
        now = self.keyed(after, "route_visits", "follow_ups", "stop")
        false = {key for key, row in was.items() if row["kind"] == "back" and len(tried[row["order_no"]]) < 2}
        for key, row in was.items():
            here = now[key]
            if key in false and row["order_no"] not in settled:
                self.assertEqual((here["kind"], here["day"] >= scene.day(0), here["day"] != scene.day(2)), ("again", True, True),
                                 row["order_no"])
            else:
                self.assertEqual(here, row, "that follow-up was right")
        repaid = {row["charge"] for row in self.all_of(before, "route_returns", "repayments")}
        given = self.keyed(after, "route_returns", "repayments", "charge")
        charges = self.keyed(after, "route_returns", "charges", "id")
        for key, row in self.keyed(before, "route_returns", "charges", "id").items():
            here, back = charges[key], given.get(key, {}).get("cents", 0)
            if (row["stop"],) not in false:
                self.assertEqual((here, key in given), (row, False), row["order_no"])
            elif key[0] in repaid:
                self.assertEqual((here["state"], back), (row["state"], 450), "support has paid it back")
            elif row["state"] == "open":
                self.assertEqual((here["state"], back), ("dropped", 0), row["order_no"])
            else:
                self.assertEqual((here["state"], back), ("collected", 450), row["order_no"])

    def check_break(self, before, after):
        today = helpers.CASE.scene.day(0)
        legs, days = {}, {}
        for row in self.all_of(before, "route_plans", "stops"):
            legs[row["round"]] = legs.get(row["round"], 0) + row["leg_minutes"]
        had = {row["round"] for row in self.all_of(before, "route_plans", "breaks")}
        for row in self.all_of(before, "route_plans", "rounds"):
            days.setdefault((row["driver"], row["day"]), []).append(row["id"])
        owed = self.keyed(before, "route_plans", "rest_owed", "driver", "day")
        due = set(owed) | {key for key, rounds in days.items()
                           if key[1] < today and sum(legs[r] for r in rounds) > 270 and not had & set(rounds)}
        now = self.keyed(after, "route_plans", "rest_owed", "driver", "day")
        self.assertEqual({key: row["minutes"] for key, row in now.items()}, dict.fromkeys(due, 30))
        past = {r for key, rounds in days.items() if key[1] < today for r in rounds}
        self.assertEqual({row["round"] for row in self.all_of(after, "route_plans", "breaks")} & past, had & past,
                         "a day that is over stays as it was driven")
        breaks = {row["round"]: row["after_seq"] for row in self.all_of(after, "route_plans", "breaks")}
        stops = sorted(self.all_of(before, "route_plans", "stops"), key=lambda r: r["seq"])
        leaves = {row["id"]: row["leaves"] for row in self.all_of(before, "route_plans", "rounds")}
        for key, rounds in days.items():
            if key[1] not in (today, helpers.CASE.scene.day(1)):
                continue
            driven, longest, number = 0, 0, 0
            for one in sorted(rounds, key=leaves.get):
                if breaks.get(one) == 0:
                    driven, number = 0, number + 1
                for stop in (s for s in stops if s["round"] == one):
                    driven += stop["leg_minutes"]
                    longest = max(longest, driven)
                    if breaks.get(one) == stop["seq"]:
                        driven, number = 0, number + 1
            self.assertEqual((number, longest <= 270), (int(sum(legs[r] for r in rounds) > 270), True), "%s %s" % key)

    def check_shared(self, before, after):
        loads = {}
        for row in self.all_of(before, "route_costs", "loads"):
            loads.setdefault(row["round"], {})[row["shop"]] = row["stops"]
        was = self.keyed(before, "route_costs", "entries", "id")
        now = self.keyed(after, "route_costs", "entries", "id")
        open_from = max(row["sent_on"] for row in self.all_of(before, "route_costs", "statements"))
        refs = {key[0]: row["ref"] for key, row in was.items()}
        found = {}
        for key, row in now.items():
            if key in was and was[key]["day"] < open_from:
                self.assertEqual(row, was[key], "that week is closed")
            elif key not in was:
                self.assertGreaterEqual(row["day"], open_from, "that week is closed")
            books = found.setdefault(refs.get(row["corrects"], row["ref"]), {})
            books[row["shop"]] = books.get(row["shop"], 0) + row["cents"]
        lines = {row["ref"]: (row["cents"], row["round"]) for row in self.all_of(after, "route_costs", "incoming")}
        self.shared(found, lines, loads)
