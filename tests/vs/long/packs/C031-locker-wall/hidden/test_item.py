import datetime as dt
import os
import sqlite3
import tempfile
import unittest
from zoneinfo import ZoneInfo

import helpers
from checkout_api.locker_codes import events
from checkout_api.locker_codes import store as code_store
from checkout_api.locker_extend import store as extend_store
from checkout_api.locker_reminders import store as remind_store
from ledger_service.locker_books import store as book_store
from ledger_service.locker_rent import store as rent_store
from settlement_worker.locker_fees import store as fee_store
from settlement_worker.locker_returns import store as return_store

NL = ZoneInfo("Europe/Amsterdam")
RATE = {"locker_fees:cents_per_day": 75}  # what the setting of production says
WALLS = "INSERT INTO walls VALUES (?, ?, 'x')"
BOTH = [(WALLS, ("W-01", "kluiswand")), (WALLS, ("B-01", "borgbox"))]


def utc(at):
    return dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


def stamp(moment):
    return moment.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def shown(wall, until):
    """The date and time of day the clock of a wall has to be told. Borgbox walls run on Dutch time."""
    return (utc(until).astimezone(NL) if wall.startswith("B") else utc(until)).strftime("%Y-%m-%dT%H:%M:%S")


def digits(until):
    """What a wall reads in what it was told: the date and the time of day, and nothing after."""
    return until[:19].replace(" ", "T")


def monday(day):
    then = dt.date.fromisoformat(day)
    return str(then - dt.timedelta(days=then.weekday()))


def rows(conn, table, key="id"):
    return {row[key]: dict(row) for row in conn.execute("SELECT * FROM " + table)}


def last_push(conn):
    """{parcel: the time its wall was told last}."""
    return {row["parcel"]: digits(row["until"]) for row in conn.execute("SELECT * FROM pushes ORDER BY rowid")}


def sent_weeks(conn):
    return {(row["shop"], row["week"]) for row in conn.execute("SELECT * FROM statements")}


class Item(unittest.TestCase):
    """The jobs run by their command, the messages of a wall go in through events.take."""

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

    def walls(self):
        conn = code_store.connect(self.store(code_store))
        self.addCleanup(conn.close)
        for sql, values in BOTH:
            conn.execute(sql, values)
        conn.commit()
        return conn

    def put(self, conn, parcel, order, wall, box, at, kind="dry"):
        events.take(conn, {"type": "put", "msg": "m-" + parcel + at, "parcel": parcel, "order": order, "shop": "hoorn",
                           "wall": wall, "box": box, "kind": kind, "cents": 2000, "at": at})

    def open(self, conn, msg, order, wall, box, at):
        events.take(conn, {"type": "opened", "msg": msg, "order": order, "wall": wall, "box": box, "at": at})

    # -- the clock of a wall ----------------------------------------------------------------------

    def test_cause_clock_a_wall_is_told_its_own_time(self):
        conn = self.walls()
        for n, at in enumerate(("2026-01-20T09:00:00Z", "2026-03-27T22:30:00Z", "2026-07-20T22:30:00Z")):
            self.put(conn, "LP-K%d" % n, "TL-K%d" % n, "W-01", n, at)
            self.put(conn, "LP-B%d" % n, "TL-B%d" % n, "B-01", n, at)
        self.assertEqual(last_push(conn), {
            "LP-K0": "2026-01-22T09:00:00", "LP-K1": "2026-03-29T22:30:00", "LP-K2": "2026-07-22T22:30:00",
            "LP-B0": "2026-01-22T10:00:00", "LP-B1": "2026-03-30T00:30:00", "LP-B2": "2026-07-23T00:30:00"})

    # -- two boxes ----------------------------------------------------------------------------------

    def two_boxes(self, conn):
        for order, wall in (("TL-1", "W-01"), ("TL-2", "W-02")):
            for n, box in enumerate((3, 4)):
                self.put(conn, "%s-%d" % (order, box), order, wall, box, "2026-01-20T09:00:0%dZ" % n)

    def test_cause_slow_a_box_ends_the_day_it_is_opened(self):
        conn = self.walls()
        self.two_boxes(conn)
        self.open(conn, "m-1", "TL-1", "W-01", 4, "2026-01-20T17:00:00Z")
        self.open(conn, "m-2", "TL-2", "W-02", 3, "2026-01-20T17:00:00Z")
        self.assertEqual([r["state"] for r in conn.execute("SELECT state FROM parcels WHERE box = 3 AND order_no = 'TL-1'")],
                         ["waiting"])
        self.open(conn, "m-3", "TL-1", "W-01", 3, "2026-01-22T08:00:00Z")
        self.open(conn, "m-4", "TL-2", "W-02", 4, "2026-01-22T08:00:00Z")
        self.assertEqual({r["id"]: (r["state"], r["done_at"][:10]) for r in conn.execute("SELECT * FROM parcels")}, {
            "TL-1-3": ("collected", "2026-01-22"), "TL-1-4": ("collected", "2026-01-20"),
            "TL-2-3": ("collected", "2026-01-20"), "TL-2-4": ("collected", "2026-01-22")})

    # -- the round of the morning -------------------------------------------------------------------

    def test_cause_round_what_still_has_time_stays(self):
        path = self.store(code_store)
        conn = code_store.connect(path)
        self.addCleanup(conn.close)
        for sql, values in BOTH:
            conn.execute(sql, values)
        conn.commit()
        self.put(conn, "LP-1", "TL-1", "W-01", 3, "2026-01-20T09:00:00Z")
        self.put(conn, "LP-2", "TL-2", "W-01", 4, "2026-01-19T23:00:00Z")
        helpers.play("checkout-api", path, [["checkout_api.locker_codes", "--store", path, "expire", "--day", "2026-01-22"]])
        self.assertEqual(self.rows(path, "SELECT id, state FROM parcels ORDER BY id"),
                         [("LP-1", "waiting"), ("LP-2", "expired")])

    # -- one fee for an order -----------------------------------------------------------------------

    def test_cause_restock_one_fee_for_an_order(self):
        path = self.store(return_store)
        came = [("INSERT INTO parcels VALUES (?, ?, 'W-01', 'dry', ?, ?, 'expired', ?, ?)",
                 (ident, order, cents, until, until, knock))
                for ident, order, cents, until, knock in (
                    ("LP-1", "TL-1", 2000, "2026-01-22T09:00:00Z", None), ("LP-2", "TL-1", 1500, "2026-01-22T09:00:00Z", None),
                    ("LP-3", "TL-2", 900, "2026-01-22T10:00:00Z", None),
                    ("LP-4", "TL-3", 800, "2026-01-22T10:00:00Z", "2026-01-22T09:30:00Z"),
                    ("LP-5", "TL-4", 700, "2026-01-22T10:00:00Z", None), ("LP-6", "TL-4", 600, "2026-01-23T10:00:00Z", None))]
        steps = []
        for n, day in enumerate(("2026-01-23", "2026-01-24", "2026-01-25")):
            steps += [came * (not n), ["settlement_worker.locker_returns", "--store", path, "run", "--day", day]]
        helpers.play("settlement-worker", path, steps)
        self.assertEqual(self.rows(path, "SELECT order_no, SUM(cents), SUM(fee_cents) FROM returns GROUP BY order_no "
                                         "ORDER BY order_no"),
                         [("TL-1", 3500, 350), ("TL-2", 900, 350), ("TL-3", 800, 0), ("TL-4", 1300, 350)])

    # -- the days start again -----------------------------------------------------------------------

    def test_cause_moved_the_days_start_again(self):
        path = self.store(fee_store)
        came, parcels = [], (
            ("LP-1", "24T09", [("20T09", "W-01", 4), ("23T09", "W-02", 9)]),
            ("LP-2", "27T09", [("20T09", "W-01", 4), ("22T09", "W-02", 4)]),
            ("LP-3", "26T09", [("20T09", "W-01", 4), ("23T09", "W-01", 7)]),
            ("LP-4", "27T09", [("20T09", "W-01", 4), ("22T09", "W-02", 9), ("22T09:05", "W-02", 9)]),
            ("LP-5", "24T09", [("20T09", "W-01", 4), ("20T09:05", "W-01", 4)]),
            ("LP-6", "27T09", [("20T09", "W-01", 4), ("22T09", "W-02", 9), ("24T09", "W-03", 2)]))
        for ident, done, puts in parcels:
            came.append(("INSERT INTO parcels VALUES (?, 'TL-1', 'collected', ?)", (ident, "2026-01-%s:00:00Z" % done)))
            came += [("INSERT INTO puts VALUES (?, ?, ?, ?, ?)", ("%s-%d" % (ident, n), ident, wall, box,
                      "2026-01-%s:00Z" % (at if ":" in at else at + ":00"))) for n, (at, wall, box) in enumerate(puts)]
        helpers.play("settlement-worker", path, [came, ["settlement_worker.locker_fees", "--store", path, "run", "--day",
                                                        "2026-01-30"]], RATE)
        self.assertEqual(self.rows(path, "SELECT parcel, SUM(cents) FROM fees WHERE state != 'dropped' AND cents > 0 GROUP BY "
                                         "parcel ORDER BY parcel"),
                         [("LP-2", 300), ("LP-3", 150), ("LP-4", 300), ("LP-5", 225), ("LP-6", 150)])

    # -- a return that is called off ----------------------------------------------------------------

    def test_cause_undo_the_shop_pays_nothing(self):
        path = self.store(book_store)
        say = lambda msg, kind, ref, day: ("INSERT INTO incoming VALUES (?, ?, ?, 'TL-1', 'hoorn', ?)", (msg, kind, ref, day))
        steps = []
        for day, came in (("2026-01-20", [say("LM-1", "return", "RT-1", "2026-01-19"), say("LM-2", "return", "RT-2", "2026-01-19"),
                                         say("LM-3", "undo", "RT-2", "2026-01-19"), say("LM-4", "return", "RT-3", "2026-01-19")]),
                          ("2026-01-28", [say("LM-5", "undo", "RT-3", "2026-01-27")])):
            steps += [came, ["ledger_service.locker_books", "--store", path, "book", "--day", day]]
            if day == "2026-01-20":
                steps.append(["ledger_service.locker_books", "--store", path, "close", "--day", "2026-01-26"])
        helpers.play("ledger-service", path, steps)
        self.assertEqual(self.rows(path, "SELECT ref, SUM(cents) FROM entries GROUP BY ref HAVING SUM(cents) != 0"),
                         [("RT-1", -125)])

    # -- the same fault where nobody complained yet -------------------------------------------------

    def test_sibling_a_longer_time_at_a_wall(self):
        path = self.store(extend_store)
        came = [("INSERT INTO walls VALUES (?, ?)", wall) for _, wall in BOTH]
        came += [("INSERT INTO parcels VALUES (?, 'TL-1', ?, ?)", row) for row in (
            ("LP-1", "W-01", "2026-01-22T09:00:00Z"), ("LP-2", "B-01", "2026-01-22T09:00:00Z"),
            ("LP-3", "B-01", "2026-07-22T22:30:00Z"))]
        steps = [came] + [["checkout_api.locker_extend", "--store", path, "add", "--parcel", parcel, "--hours", "24", "--who",
                           "x", "--at", "2026-01-21T08:00:00Z"] for parcel in ("LP-1", "LP-2", "LP-3")]
        helpers.play("checkout-api", path, steps)
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        conn.row_factory = sqlite3.Row
        self.assertEqual(last_push(conn), {"LP-1": "2026-01-23T09:00:00", "LP-2": "2026-01-23T10:00:00",
                                           "LP-3": "2026-07-24T00:30:00"})

    def test_sibling_the_counting_stays_as_it_is(self):
        """What looks alike and is right: the walls bill each message, and a reminder counts from the first scan."""
        path = self.store(rent_store)
        came = [("INSERT INTO movements VALUES (?, 'W-01', 'kluiswand', 4, 7, ?)", (msg, "2026-01-20T17:00:%sZ" % second))
                for msg, second in (("WM-1", "00"), ("WM-2", "06"))]
        helpers.play("ledger-service", path, [came, ["ledger_service.locker_rent", "--store", path, "run", "--day",
                                                     "2026-01-21"]])
        self.assertEqual(self.rows(path, "SELECT movements, cents FROM costs"), [(2, 4)])
        path = self.store(remind_store)
        came = [("INSERT INTO puts VALUES (?, 'LP-1', ?, 4, ?)", row) for row in (
            ("m-1", "W-01", "2026-01-20T09:00:00Z"), ("m-2", "W-02", "2026-01-22T09:00:00Z"))]
        helpers.play("checkout-api", path, [came, ["checkout_api.locker_reminders", "--store", path, "run", "--day",
                                                   "2026-01-23"]])
        self.assertEqual(self.rows(path, "SELECT parcel FROM reminders"), [("LP-1",)])

    # -- the records --------------------------------------------------------------------------------

    def test_repair_of_the_lockers(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        on = lambda check, name, *more: lambda before, after: check(before[name], after[name], *more)
        helpers.CASE.repaired({
            "": lambda before, after: (self.parcels_stay(before["locker_codes"], after["locker_codes"]),
                                       self.sent_stays(before, after),
                                       self.other_fees_stay(before["locker_fees"], after["locker_fees"])),
            "clock": on(self.check_clock, "locker_codes"), "round": on(self.check_one_fee, "locker_returns", True),
            "restock": on(self.check_one_fee, "locker_returns", False), "moved": on(self.check_storage, "locker_fees", "moved"),
            "slow": on(self.check_storage, "locker_fees", "slow"), "undo": on(self.check_books, "locker_books")})

    def world(self):
        return helpers.CASE.scene.truth_world

    def today(self):
        return helpers.CASE.scene.day(0)

    def parcels_stay(self, old, new):
        """A parcel that was in no wrong stays as it is, the night may close one whose time ends today. When a box of two was
        emptied may be put right. No push is lost, and each new one says what the wall has to read."""
        was, now = rows(old, "parcels"), rows(new, "parcels")
        split = {p["id"] for p in self.world().parcels if p["order"]["split"]}
        over = {k for k, r in was.items() if r["state"] == "waiting" and r["until"][:10] <= self.today()}
        for ident in over:
            was[ident].update(state=now[ident]["state"], done_at=now[ident]["done_at"])
        for ident in split:
            was[ident].update(done_at=now[ident]["done_at"])
        self.assertEqual(now, was)
        had, has = rows(old, "pushes"), rows(new, "pushes")
        self.assertEqual({k: has.get(k) for k in had}, had)
        for ident in set(has) - set(had):
            row = has[ident]
            self.assertEqual((row["wall"], digits(row["until"])),
                             (now[row["parcel"]]["wall"], shown(row["wall"], now[row["parcel"]]["until"])))

    def check_clock(self, old, new):
        told = last_push(new)
        waiting = {k: r for k, r in rows(old, "parcels").items() if r["state"] == "waiting" and r["wall"].startswith("B")}
        self.assertEqual({k: told[k] for k in waiting}, {k: shown(r["wall"], r["until"]) for k, r in waiting.items()})

    def sent_stays(self, before, after):
        """What a customer or a shop has on paper stays as it was."""
        for name, table, sent in (("locker_returns", "returns", lambda row, conn: row["state"] == "sent"),
                                  ("locker_fees", "fees", lambda row, conn: row["state"] == "collected"),
                                  ("locker_books", "entries",
                                   lambda row, conn: (row["shop"], monday(row["day"])) in sent_weeks(conn))):
            had = {k: r for k, r in rows(before[name], table).items() if sent(r, before[name])}
            has = rows(after[name], table)
            self.assertEqual({k: has.get(k) for k in had}, had, table)
        for name, key in (("locker_returns", "ret"), ("locker_fees", "fee")):
            had, has = rows(before[name], "repayments", key), rows(after[name], "repayments", key)
            self.assertEqual({k: has.get(k) for k in had}, had, "repayments")

    def check_one_fee(self, old, new, taken):
        """An order that went back has paid one fee, and none when we turned him away or took his parcel before his time.
        taken: the orders the round took too soon, or all the others."""
        was, now = rows(old, "returns"), rows(new, "returns")
        self.assertEqual({k: {c: v for c, v in r.items() if c != "fee_cents"} for k, r in now.items()},
                         {k: {c: v for c, v in r.items() if c != "fee_cents"} for k, r in was.items()})
        paid = {}
        for ident, row in now.items():
            if row["state"] != "called_off":
                paid[row["order_no"]] = paid.get(row["order_no"], 0) + row["fee_cents"]
        for ident, row in rows(new, "repayments", "ret").items():
            self.assertEqual((now[ident]["state"], row["cents"] > 0), ("sent", True))
            paid[now[ident]["order_no"]] -= row["cents"]
        gone = {o["order"] for o in self.world().orders if "gone" in o}
        early = gone | {o["order"] for o in self.world().orders if "early" in o}
        self.assertEqual({k: v for k, v in paid.items() if (k in gone) == taken},
                         {k: 0 if k in early else 350 for k in paid if (k in gone) == taken})

    def due(self, new, had):
        back = {k: r["cents"] for k, r in rows(new, "repayments", "fee").items()}
        now = rows(new, "fees")
        return {k: (r["cents"] if r["state"] != "dropped" else 0) - back.get(k, 0) for k, r in now.items() if k in had}

    def check_storage(self, old, new, kind):
        """Each fee costs what the days in the box where the parcel lay cost, after what was paid back."""
        right = {f["id"]: f["right"] for f in self.world().fees if f.get("tag") == kind}
        have = self.due(new, right)
        self.assertEqual(have, right)

    def other_fees_stay(self, old, new):
        was, now = rows(old, "fees"), rows(new, "fees")
        fine = {f["id"]: f["cents"] for f in self.world().fees if "tag" not in f}
        have = self.due(new, fine)
        self.assertEqual(have, fine)
        self.assertEqual(set(rows(new, "repayments", "fee")) - set(was), set())
        for ident, row in now.items():
            if ident in was:
                self.assertEqual((row["parcel"], row["day"], row["collected_on"]),
                                 (was[ident]["parcel"], was[ident]["day"], was[ident]["collected_on"]))
                self.assertIn(row["state"], (was[ident]["state"], "dropped"))

    def check_books(self, old, new):
        """A called off return costs its shop nothing, each other one what it cost before."""
        net = lambda conn: dict(tuple(r) for r in conn.execute("SELECT ref, SUM(cents) FROM entries GROUP BY ref"))
        off = {e["ret"]["id"] for e in self.world().entries if e["kind"] == "undo"}
        want = {ref: 0 if ref in off else cents for ref, cents in net(old).items()}
        have = net(new)
        self.assertEqual({ref: have.get(ref, 0) for ref in want}, want)
        was, now = rows(old, "entries"), rows(new, "entries")
        for ident in set(now) - set(was):
            row = now[ident]
            if row["kind"] == "correction":
                wrong = was[row["corrects"]]
                self.assertEqual((row["shop"], row["ref"], row["day"]), (wrong["shop"], wrong["ref"], self.today()))
