import os
import tempfile
import unittest

import helpers
from checkout_api.slot_bookings import store as booking_store
from checkout_api.slot_places import store as place_store
from ledger_service.slot_books import store as book_store
from ledger_service.slot_usage import store as usage_store
from settlement_worker.slot_fees import store as fee_store
from settlement_worker.slot_fines import store as fine_store
from settlement_worker.slot_late import store as late_store

DAYS = ["2026-04-%02d" % day for day in range(10, 20)]
ON = DAYS[7]  # a delivery day


class Item(unittest.TestCase):
    """The jobs run as they run in production, by their command. What a function in them is called or takes is up to whoever
    puts it right."""

    def store(self, module):
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        module.connect(path).close()
        return path

    def rows(self, module, path, sql):
        conn = module.connect(path)
        try:
            return [tuple(row) for row in conn.execute(sql)]
        finally:
            conn.close()

    def play(self, repo, module, path, runs, settings=None):
        """runs: [(command, day or None, [(SQL, values) of what came in before it]), ...]."""
        steps = []
        for command, day, came in runs:
            steps.append(came)
            steps.append(["%s.%s" % (repo.replace("-", "_"), module), "--store", path, command]
                         + (["--day", day] if day else []))
        helpers.play(repo, path, steps, settings)

    # -- bookings

    def booked(self, *nights):
        """nights: lists of (kind, request, order, day, hour). Returns (order, day, hour, cents, state) of each booking."""
        path, seq, runs = self.store(booking_store), 0, []
        for n, night in enumerate(nights):
            came = []
            for kind, request, order, day, hour in night:
                seq += 1
                came.append(("INSERT INTO requests (seq, kind, request, order_no, shop, zone, day, hour, at) VALUES "
                             "(?, ?, ?, ?, 'delft', '2611', ?, ?, ?)",
                             (seq, kind, request, order, day, hour, "%sT10:%02d:00Z" % (DAYS[n], seq))))
            runs.append(("run", None, came))
        self.play("checkout-api", "slot_bookings", path, runs, {"slot_bookings:cents.peak": 445, "slot_bookings:cents.day": 295})
        return self.rows(booking_store, path, "SELECT order_no, day, hour, cents, state FROM bookings ORDER BY order_no, state, day")

    def test_cause_twice_an_order_has_one_booking(self):
        book = lambda request, order="DO1", hour=18: ("book", request, order, ON, hour)
        one = [("DO1", ON, 18, 445, "booked")]
        self.assertEqual(
            [self.booked([book("RQ-1"), book("RQ-2")]), self.booked([book("RQ-1")], [book("RQ-2")]),
             self.booked([book("RQ-1"), book("RQ-1")]), self.booked([book("RQ-1"), book("RQ-2", "DO2")])],
            [one, one, one, one + [("DO2", ON, 18, 445, "booked")]])

    def test_cause_twice_what_was_cancelled_can_be_booked_again(self):
        self.assertEqual(self.booked([("book", "RQ-1", "DO1", ON, 18), ("cancel", "RQ-2", "DO1", ON, 18)],
                                     [("book", "RQ-3", "DO1", DAYS[8], 9)]),
                         [("DO1", DAYS[8], 9, 295, "booked"), ("DO1", ON, 18, 445, "cancelled")])

    def test_cause_twice_a_move_still_moves(self):
        self.assertEqual(self.booked([("book", "RQ-1", "DO1", ON, 18)], [("move", "RQ-2", "DO1", DAYS[8], 9)]),
                         [("DO1", DAYS[8], 9, 295, "booked")])

    # -- places

    def places(self, *nights):
        """nights: (zones that changed hall, [(kind, booking, zone, hour), ...]). Returns {(hall, hour): places}."""
        path, seq, runs = self.store(place_store), 0, []
        for n, (changed, messages) in enumerate(nights):
            came = [("INSERT OR REPLACE INTO zones (zone, hall) VALUES (?, ?)", row) for row in changed]
            for kind, booking, zone, hour in messages:
                seq += 1
                came.append(("INSERT INTO messages (seq, kind, booking, zone, day, hour, at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                             (seq, kind, booking, zone, ON, hour, DAYS[n] + "T12:00:00Z")))
            runs.append(("run", DAYS[n], came))
        self.play("checkout-api", "slot_places", path, runs)
        return {(hall, hour): places for hall, hour, places in self.rows(
            place_store, path, "SELECT hall, hour, SUM(places) FROM taken WHERE day = '%s' GROUP BY hall, hour" % ON) if places}

    START = ([("1011", "amersfoort"), ("2611", "amersfoort")], [
        ("take", "SL-1", "1011", 10), ("take", "SL-2", "1011", 10), ("take", "SL-3", "2611", 10), ("take", "SL-4", "1011", 14)])

    def test_cause_hall_what_was_booked_before_goes_with_the_area(self):
        moved = [("1011", "zaandam")]
        self.assertEqual(self.places(self.START, (moved, [])),
                         {("zaandam", 10): 2, ("zaandam", 14): 1, ("amersfoort", 10): 1})

    def test_cause_hall_a_place_is_given_back_where_it_is(self):
        moved = [("1011", "zaandam")]
        later = [("release", "SL-1", "1011", 10), ("take", "SL-5", "1011", 10), ("release", "SL-4", "1011", 14),
                 ("take", "SL-4", "1011", 15), ("release", "SL-3", "2611", 10)]
        self.assertEqual(self.places(self.START, (moved, later), ([], [("take", "SL-6", "2611", 10)])),
                         {("zaandam", 10): 2, ("zaandam", 15): 1, ("amersfoort", 10): 1})

    # -- fees

    def charged(self, *nights, **options):
        """nights: lists of (booking, kind, hour, cents, minute the customer did it), in the order they arrive."""
        path, seq, runs = self.store(fee_store), 0, []
        for n, night in enumerate(nights):
            came = []
            for booking, kind, hour, cents, minute in night:
                seq += 1
                came.append(("INSERT INTO events (seq, booking, order_no, shop, kind, day, hour, cents, at) VALUES "
                             "(?, ?, 'DO1', 'delft', ?, ?, ?, ?, ?)",
                             (seq, booking, kind, DAYS[4], hour, cents, "%sT10:%02d:00Z" % (DAYS[0], minute))))
            runs.append(("charge", DAYS[n + 1], came))
        runs += [("charge", day, []) for day in (DAYS[5], DAYS[6])]
        self.play("settlement-worker", "slot_fees", path, runs)
        return self.rows(fee_store, path, "SELECT booking, cents FROM charges ORDER BY booking")

    def test_cause_order_a_cancel_stays_when_an_older_move_comes_late(self):
        booked = [("SL-1", "booked", 10, 295, 1), ("SL-2", "booked", 10, 295, 2)]
        cancel = ("SL-1", "cancelled", 14, 295, 20)
        move = ("SL-1", "moved", 14, 295, 10)
        self.assertEqual([self.charged(*nights) for nights in (
            [booked + [cancel, move]], [booked, [cancel], [move]], [booked + [cancel], [move]])], [[("SL-2", 295)]] * 3)

    def test_cause_order_the_last_move_counts(self):
        booked = [("SL-1", "booked", 10, 295, 1)]
        first, second = ("SL-1", "moved", 18, 445, 10), ("SL-1", "moved", 9, 295, 20)
        up, down = ("SL-1", "moved", 9, 295, 10), ("SL-1", "moved", 18, 445, 20)
        self.assertEqual([self.charged(*nights) for nights in (
            [booked + [second, first]], [booked, [second], [first]], [booked + [down, up]])],
            [[("SL-1", 295)], [("SL-1", 295)], [("SL-1", 445)]])

    def test_cause_order_a_booked_that_comes_after_its_move(self):
        self.assertEqual([self.charged([("SL-1", "moved", 18, 445, 10), ("SL-1", "booked", 10, 295, 1)]),
                          self.charged([("SL-1", "moved", 18, 445, 10)])], [[("SL-1", 445)]] * 2)

    # -- late

    def drops(self, *nights):
        """nights: lists of (booking, visit, clock on the delivery day). The hour of every booking ends at 19:00. Returns
        (credits, arrivals)."""
        path, seq, runs = self.store(late_store), 0, []
        slots = [("INSERT INTO slots (booking, order_no, shop, day, hour, cents) VALUES (?, 'DO1', 'delft', ?, 18, 395)",
                  ("SL-%d" % n, DAYS[0])) for n in range(1, 4)]
        for n, night in enumerate(nights):
            came = list(slots) if not n else []
            for booking, visit, clock in night:
                seq += 1
                moment = "%sT%s:00Z" % (DAYS[0], clock)
                came.append(("INSERT INTO inbox (seq, msg, booking, visit, arrived, at) VALUES (?, ?, ?, ?, ?, ?)",
                             (seq, "DM-%d" % seq, booking, visit, moment, moment)))
            runs.append(("run", DAYS[n + 1], came))
        self.play("settlement-worker", "slot_late", path, runs, {"slot_late:grace_minutes": 15})
        return (self.rows(late_store, path, "SELECT booking, cents FROM credits ORDER BY booking"),
                self.rows(late_store, path, "SELECT booking, substr(arrived, 12, 5) FROM arrivals ORDER BY booking"))

    def test_cause_late_a_second_visit_is_not_the_arrival(self):
        same = [("SL-1", 1, "18:20"), ("SL-1", 2, "21:00"), ("SL-2", 1, "19:40"), ("SL-2", 2, "21:30"), ("SL-3", 1, "19:10")]
        self.assertEqual(
            [self.drops(same), self.drops([("SL-1", 1, "18:20")], [("SL-1", 2, "21:00")])],
            [([("SL-2", 395)], [("SL-1", "18:20"), ("SL-2", "19:40"), ("SL-3", "19:10")]), ([], [("SL-1", "18:20")])])

    def test_cause_late_a_time_sent_again_still_counts(self):
        self.assertEqual(self.drops([("SL-1", 1, "19:40"), ("SL-1", 1, "19:05"), ("SL-2", 1, "19:05"), ("SL-2", 1, "19:40")]),
                         ([("SL-2", 395)], [("SL-1", "19:05"), ("SL-2", "19:40")]))

    # -- books

    def books(self, *nights):
        """nights: lists of (kind, ref, booking, cents). Returns (kind, ref, cents) of the entries."""
        path, seq, runs = self.store(book_store), 0, []
        for n, night in enumerate(nights):
            came = []
            for kind, ref, booking, cents in night:
                seq += 1
                came.append(("INSERT INTO feed (seq, kind, ref, booking, shop, cents, at) VALUES (?, ?, ?, ?, 'delft', ?, ?)",
                             (seq, kind, ref, booking, cents, DAYS[n] + "T02:30:00Z")))
            runs.append(("book", DAYS[n], came))
        self.play("ledger-service", "slot_books", path, runs)
        return self.rows(book_store, path, "SELECT kind, ref, SUM(cents) FROM entries GROUP BY kind, ref ORDER BY ref")

    def test_cause_part_every_amount_that_goes_back_is_booked(self):
        fee, one, two = ("fee", "SF-1", "SL-1", 395), ("back", "SC-1", "SL-1", 100), ("back", "SC-2", "SL-1", 100)
        other = ("back", "SC-3", "SL-2", 50)
        want = [("back", "SC-1", -100), ("back", "SC-2", -100), ("back", "SC-3", -50), ("fee", "SF-1", 395)]
        self.assertEqual([self.books([fee, one, two, other]), self.books([fee, one], [two, other])], [want, want])

    def test_cause_part_a_row_that_comes_again_is_booked_once(self):
        fee, back = ("fee", "SF-1", "SL-1", 395), ("back", "SC-1", "SL-1", 100)
        want = [("back", "SC-1", -100), ("fee", "SF-1", 395)]
        self.assertEqual([self.books([fee, back, fee, back]), self.books([fee, back], [back, fee])], [want, want])

    # -- the neighbours

    def test_sibling_a_fine_is_about_the_first_visit(self):
        path = self.store(fine_store)
        day, after = "2027-06-10", "2027-06-11"  # long after the day the fines start
        rounds = [("INSERT INTO rounds (booking, carrier, day, hour) VALUES (?, 'veldhof', ?, 18)", ("SL-%d" % n, day))
                  for n in range(1, 4)]
        drop = lambda seq, booking, visit, clock: (
            "INSERT INTO inbox (seq, msg, booking, visit, arrived, at) VALUES (?, ?, ?, ?, ?, ?)",
            (seq, "DM-%d" % seq, booking, visit, "%sT%s:00Z" % (day, clock), "%sT%s:00Z" % (day, clock)))
        came = rounds + [drop(1, "SL-1", 1, "18:20"), drop(2, "SL-1", 2, "21:00"), drop(3, "SL-2", 1, "19:05"),
                         drop(4, "SL-2", 1, "19:40"), drop(5, "SL-3", 1, "19:40"), drop(6, "SL-3", 1, "19:05")]
        self.play("settlement-worker", "slot_fines", path, [("run", after, came)], {"slot_fines:fine_cents": 750})
        self.assertEqual(self.rows(fine_store, path, "SELECT booking, cents FROM fines"), [("SL-2", 750)])

    def test_sibling_a_delivery_is_counted_once_however_often_it_is_scanned(self):
        path = self.store(usage_store)
        came = [("INSERT INTO scans (seq, booking, hall, day, bags, at) VALUES (?, ?, 'zaandam', ?, ?, ?)",
                 (seq, booking, DAYS[0], bags, DAYS[0] + "T09:00:00Z"))
                for seq, (booking, bags) in enumerate((("SL-1", 4), ("SL-2", 2), ("SL-1", 1)), 1)]
        self.play("ledger-service", "slot_usage", path, [("count", DAYS[1], came)])
        self.assertEqual(self.rows(usage_store, path, "SELECT deliveries FROM loads"), [(2,)])

    # -- the records

    def test_repair_of_the_bookings_the_fees_and_the_books(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({"": self.nothing_else, "twice": self.check_twice, "hall": self.check_places,
                               "order": self.check_order, "late": self.check_late, "part": self.check_part})

    @staticmethod
    def table(stores, module, name, key):
        return {row[key]: dict(row) for row in stores[module].execute("SELECT * FROM " + name)}

    def truth(self, before):
        """(the bookings an order has too many, {booking: its newest event}, {booking: first arrival})"""
        scene = helpers.CASE.scene
        first, extra = {}, set()
        for row in before["slot_bookings"].execute("SELECT id, order_no FROM bookings WHERE state = 'booked' ORDER BY id"):
            if row["order_no"] in first:
                extra.add(row["id"])
            first.setdefault(row["order_no"], row["id"])
        newest = {}
        for row in before["slot_fees"].execute("SELECT * FROM events ORDER BY at, seq"):
            newest[row["booking"]] = dict(row)
        visits = {line.split(",")[0]: line.split(",")[1] for line in scene.sheets["first_visits"].split("\n")[1:] if line}
        return extra, newest, visits

    def dups(self, before):
        """Every booking that was one too many, also those that are cancelled by now."""
        return set(helpers.CASE.scene.tags["dup"]) & {r[0] for r in before["slot_bookings"].execute("SELECT id FROM bookings")}

    @staticmethod
    def net(stores):
        """{booking: what was taken from the customer in cents}"""
        repaid = {r["charge"]: r["cents"] for r in stores["slot_fees"].execute("SELECT * FROM repayments")}
        found = {}
        for row in stores["slot_fees"].execute("SELECT * FROM charges"):
            found[row["booking"]] = found.get(row["booking"], 0) + (
                0 if row["state"] == "dropped" else row["cents"]) - repaid.get(row["id"], 0)
        return found

    @staticmethod
    def accounts(stores):
        return {r["booking"]: r["total"] for r in stores["slot_books"].execute(
            "SELECT booking, SUM(cents) AS total FROM entries GROUP BY booking")}

    def credits_of(self, stores, booking):
        return sum(r["cents"] for r in stores["slot_late"].execute(
            "SELECT cents FROM credits WHERE booking = ? AND state != 'dropped'", (booking,)))

    def nothing_else(self, before, after):
        """Nothing is taken out, and what is right stays."""
        wrong = []
        for module, name, key, free in (
                ("slot_bookings", "bookings", "id", ("state",)), ("slot_fees", "charges", "id", ("state", "cents")),
                ("slot_fees", "repayments", "charge", ()), ("slot_fees", "slots", "booking", ("state", "hour", "cents", "day")),
                ("slot_late", "arrivals", "booking", ("arrived", "msg")), ("slot_late", "credits", "id", ("state",)),
                ("slot_books", "entries", "id", ())):
            was, now = self.table(before, module, name, key), self.table(after, module, name, key)
            wrong += [(name, "gone", ident) for ident in set(was) - set(now)]
            wrong += [(name, "changed", ident) for ident, row in was.items()
                      if ident in now and any(now[ident][k] != row[k] for k in row if k not in free)]
        was, now = self.table(before, "slot_bookings", "bookings", "id"), self.table(after, "slot_bookings", "bookings", "id")
        extra = self.truth(before)[0]
        wrong += [("nobody booked that", ident) for ident in set(now) - set(was)]
        wrong += [("booking", ident) for ident, row in was.items()
                  if ident not in extra and ident in now and now[ident]["state"] != row["state"]]
        old, new = self.table(before, "slot_fees", "charges", "id"), self.table(after, "slot_fees", "charges", "id")
        wrong += [("it was collected", ident) for ident, row in old.items() if row["state"] == "collected"
                  and ident in new and (new[ident]["state"], new[ident]["cents"]) != ("collected", row["cents"])]
        old, new = self.table(before, "slot_late", "credits", "id"), self.table(after, "slot_late", "credits", "id")
        wrong += [("credit", ident) for ident, row in old.items() if (row["state"] == "sent" or row["who"] != "late")
                  and ident in new and new[ident]["state"] != row["state"]]
        wrong += [("a credit nobody is owed", ident) for ident in set(new) - set(old)]
        spoiled = set().union(*(helpers.CASE.scene.tags[tag] for tag in (
            "dup", "overtaken-record", "wrong-credit-record"))) | {
            r["booking"] for r in before["slot_late"].execute("SELECT * FROM credits")
            if r["id"] in helpers.CASE.scene.tags["unbooked-record"]}
        repaid = {r[0] for r in before["slot_fees"].execute("SELECT c.booking FROM repayments r JOIN charges c ON c.id = r.charge")}
        had, have = self.accounts(before), self.accounts(after)
        wrong += [("account", booking) for booking, total in had.items()
                  if booking not in spoiled | repaid and have.get(booking) != total]
        open_from = max(r[0] for r in before["slot_books"].execute("SELECT sent_on FROM statements"))
        entries = self.table(before, "slot_books", "entries", "id")
        wrong += [("that week is closed", ident) for ident, row in self.table(after, "slot_books", "entries", "id").items()
                  if ident not in entries and row["day"] < open_from]
        # the arrivals of the fines: left as they are, or put right from the first visit
        old = self.table(before, "slot_fines", "arrivals", "booking")
        new, visits = self.table(after, "slot_fines", "arrivals", "booking"), self.truth(before)[2]
        wrong += [("arrivals of the fines", ident) for ident, row in old.items()
                  if ident not in new or new[ident]["arrived"] not in (row["arrived"], visits.get(ident, row["arrived"]))]
        self.assertEqual(wrong, [])

    def check_twice(self, before, after):
        extra, dups = self.truth(before)[0], self.dups(before)
        now = self.table(after, "slot_bookings", "bookings", "id")
        slots = self.table(after, "slot_fees", "slots", "booking")
        taken, accounts = self.net(after), self.accounts(after)
        wrong = [("still booked", ident) for ident in extra if now[ident]["state"] != "cancelled"]
        for ident in dups:
            if ident in slots and slots[ident]["state"] != "cancelled":
                wrong.append(("still to be charged", ident))
            if taken.get(ident, 0) or accounts.get(ident, 0):
                wrong.append(("still paid for", ident, taken.get(ident, 0), accounts.get(ident, 0)))
        self.assertEqual(wrong, [])

    def check_places(self, before, after):
        """Every hour from today on has the bookings that are booked, at the hall that drives the area now."""
        today = helpers.CASE.scene.day(0)
        halls = dict(tuple(r) for r in after["slot_places"].execute("SELECT zone, hall FROM zones"))
        want = {}
        for row in after["slot_bookings"].execute("SELECT zone, day, hour FROM bookings WHERE state = 'booked' AND day >= ?",
                                                  (today,)):
            key = (halls[row["zone"]], row["day"], row["hour"])
            want[key] = want.get(key, 0) + 1
        have = {(r["hall"], r["day"], r["hour"]): r["places"] for r in after["slot_places"].execute(
            "SELECT hall, day, hour, SUM(places) AS places FROM taken WHERE day >= ? GROUP BY hall, day, hour", (today,))
            if r["places"]}
        self.assertEqual(have, want)

    def check_order(self, before, after):
        newest, dups = self.truth(before)[1], self.dups(before)
        slots, taken, had = self.table(after, "slot_fees", "slots", "booking"), self.net(after), self.net(before)
        accounts, wrong = self.accounts(after), []
        for ident, event in newest.items():
            if ident in dups:
                continue
            if event["kind"] == "cancelled":
                if slots[ident]["state"] != "cancelled":
                    wrong.append(("was cancelled", ident))
            elif (slots[ident]["state"], slots[ident]["day"], slots[ident]["hour"], slots[ident]["cents"]) != (
                    "booked", event["day"], event["hour"], event["cents"]):
                wrong.append(("is not how it was left", ident))
        charged = {r["booking"]: r["cents"] for r in before["slot_fees"].execute("SELECT * FROM charges")}
        for ident in helpers.CASE.scene.tags["overtaken-record"]:
            event = newest[ident]
            right = min(charged[ident], 0 if event["kind"] == "cancelled" else event["cents"])
            if (taken.get(ident, 0), accounts.get(ident, 0)) != (right, right - self.credits_of(after, ident)):
                wrong.append(("paid or booked", ident, right))
        wrong += [("charged by the night after", ident) for ident, cents in taken.items() if ident not in had
                  and ident not in dups and (newest[ident]["kind"] == "cancelled" or cents != newest[ident]["cents"])]
        wrong += [("back twice", row[0]) for row in before["slot_fees"].execute(
            "SELECT c.booking FROM repayments r JOIN charges c ON c.id = r.charge")
            if (taken[row[0]], accounts[row[0]]) != (0, 0)]
        self.assertEqual(wrong, [])

    def check_late(self, before, after):
        visits = self.truth(before)[2]
        was, arrivals = self.table(before, "slot_late", "arrivals", "booking"), self.table(after, "slot_late", "arrivals",
                                                                                           "booking")
        wrong = [("arrived", ident) for ident, row in was.items()
                 if arrivals[ident]["arrived"] != visits.get(ident, row["arrived"])]
        old, new = self.table(before, "slot_late", "credits", "id"), self.table(after, "slot_late", "credits", "id")
        spoiled = set(helpers.CASE.scene.tags["wrong-credit"])
        wrong += [("credit", ident) for ident, row in old.items() if row["who"] == "late"
                  and new[ident]["state"] != ("dropped" if ident in spoiled and row["state"] == "open" else row["state"])]
        accounts, taken = self.accounts(after), self.net(after)
        wrong += [("account", ident) for ident in sorted(spoiled)
                  if accounts.get(old[ident]["booking"], 0) != taken.get(old[ident]["booking"], 0)]
        self.assertEqual(wrong, [])

    def check_part(self, before, after):
        lost = set(helpers.CASE.scene.tags["unbooked-record"])
        accounts, taken = self.accounts(after), self.net(after)
        self.assertEqual([row["booking"] for row in before["slot_late"].execute("SELECT * FROM credits")
                          if row["id"] in lost and accounts.get(row["booking"], 0)
                          != taken.get(row["booking"], 0) - self.credits_of(after, row["booking"])], [])
