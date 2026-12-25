import datetime as dt
import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.shelf_promise import store as promise_store
from ledger_service.shelf_books import store as book_store
from ledger_service.shelf_claims import store as claim_store
from ledger_service.shelf_waste import store as waste_store
from settlement_worker.shelf_credits import store as credit_store
from settlement_worker.shelf_picks import store as pick_store


class Item(unittest.TestCase):
    """The jobs run as they run in production, by their command. What a function in them is called or takes is up to whoever
    puts it right."""

    def folder(self):
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        return folder.name

    def store(self, module):
        """The path of an empty store."""
        path = os.path.join(self.folder(), "a.db")
        module.connect(path).close()
        return path

    def rows(self, path, sql):
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return [tuple(row) for row in conn.execute(sql)]

    def messages(self, list_):
        path = os.path.join(self.folder(), "messages.jsonl")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("".join(json.dumps(one) + "\n" for one in list_))
        return path

    def paid(self, scans, visits=(("door", 2),), packs=4, marked=0, by_hand=False, run_on=8):
        """The cents of the credits of a parcel with one line of packs at 100 each, promised 5 days.
        scans: (msg, day of the date of the lot, what the scanner sends as date, packs). visits: (result, day, [msg]).
        All days are days of April 2026."""
        lines, picks, credits = self.store(promise_store), self.store(pick_store), self.store(credit_store)
        helpers.play("checkout-api", lines, [[(
            "INSERT INTO lines VALUES ('OL-1', 'SO1', 'yoghurt', 'dairy', 'utrecht', ?, 100, ?, 5, ?, NULL, '2026-04-01')",
            (packs, 100 * packs, marked))]])
        lots = [("INSERT INTO lots VALUES (?, 'yoghurt', 'utrecht', ?, 90, '2026-04-01')", ("LT-%d" % n, "2026-04-%02d" % lot))
                for n, (_, lot, _, _) in enumerate(scans, 1)]
        said = [{"msg": msg, "line": "OL-1", "parcel": "PB-1", "lot": "LT-%d" % n, "packs": count,
                 "at": "2026-04-02T06:%02d:00Z" % n} for n, (msg, _, _, count) in enumerate(scans, 1)]
        for one, (_, _, date, _) in zip(said, scans):
            if date != "absent":
                one["bb"] = date
        same = {}
        for one in said:  # a message that is sent again is the same message
            same.setdefault(one["msg"], one)
        helpers.play("settlement-worker", picks, [lots, ["settlement_worker.shelf_picks", "--store", picks, "take", "--file",
                                                         self.messages([same[one["msg"]] for one in said])]])
        came = [{"msg": rest[0] if rest else "DM-%d" % n, "parcel": "PB-1", "order": "SO1", "result": result,
                 "at": "2026-04-%02dT11:00:00Z" % day} for n, (result, day, *rest) in enumerate(visits, 1)]
        steps = [[("INSERT INTO parcels VALUES ('PB-1', 'SO1', 'utrecht')", ())]]
        if by_hand:
            steps.append([("INSERT INTO by_hand VALUES ('OL-1', 400, 'Sanne', '2026-04-03')", ())])
        steps += [["settlement_worker.shelf_credits", "--store", credits, "door", "--file", self.messages([one])] for one in came]
        steps.append(["settlement_worker.shelf_credits", "--store", credits, "run", "--day", "2026-04-%02d" % run_on,
                      "--lines", lines, "--picks", picks])
        helpers.play("settlement-worker", credits, steps)
        return sum(cents for cents, in self.rows(credits, "SELECT cents FROM credits WHERE state != 'withdrawn'"))

    def test_cause_lot_the_date_on_the_pack_counts(self):
        self.assertEqual([self.paid([("SM-1", 20, date, 4)]) for date in ("2026-04-05", "05-04-26")], [400, 400])

    def test_cause_lot_a_pack_that_lasts_longer_than_its_lot(self):
        self.assertEqual([self.paid([("SM-1", 4, date, 4)]) for date in ("2026-04-20", "20-04-26")], [0, 0])

    def test_cause_lot_without_a_date_the_lot_stands(self):
        self.assertEqual([self.paid([("SM-1", day, date, 4)]) for date in ("absent", None, "", "??-??-??")
                          for day in (4, 20)], [400, 0] * 4)

    def test_cause_door_the_day_it_is_left_counts(self):
        ways = [(("nobody", 2), (result, 3)) for result in ("door", "neighbour", "porch")]
        ways.append((("nobody", 2), ("nobody", 3), ("door", 4)))
        self.assertEqual([self.paid([("SM-1", 7, "2026-04-07", 4)], way) for way in ways], [400] * 4)

    def test_cause_door_nothing_while_it_was_not_left(self):
        self.assertEqual([self.paid([("SM-1", 3, "2026-04-03", 4)], way)
                          for way in ((("nobody", 2),), (("nobody", 2), ("nobody", 3)))], [0, 0])

    def test_cause_door_a_message_that_comes_again_is_the_same_visit(self):
        self.assertEqual([self.paid([("SM-1", 7, "2026-04-07", 4)], ((result, 2, "DM-1"), (result, 3, "DM-1")))
                          for result in ("door", "neighbour", "porch")], [0, 0, 0])

    def test_cause_split_each_pick_by_its_own_date(self):
        near, far = (4, "2026-04-04"), (20, "2026-04-20")
        self.assertEqual([self.paid([("SM-1",) + near + (1,), ("SM-2",) + far + (3,)]),
                          self.paid([("SM-1",) + far + (1,), ("SM-2",) + near + (3,)])], [100, 300])
        self.assertEqual([self.paid([("SM-1",) + near + (1,), ("SM-2",) + near + (3,)]),
                          self.paid([("SM-1",) + far + (1,), ("SM-2",) + far + (3,)])], [400, 0])

    def test_cause_split_a_pick_that_is_sent_again_is_paid_once(self):
        near = (4, "2026-04-04")
        self.assertEqual([self.paid([("SM-1",) + near + (4,), ("SM-1",) + near + (4,)]),
                          self.paid([("SM-1",) + near + (1,), ("SM-2",) + near + (3,), ("SM-2",) + near + (3,)])], [400, 400])

    def test_cause_split_what_gets_nothing_still_does(self):
        scans = [("SM-1", 4, "2026-04-04", 1), ("SM-2", 4, "2026-04-04", 3)]
        self.assertEqual([self.paid(scans, marked=1), self.paid(scans, by_hand=True)], [0, 0])

    def ordered(self, path, lines, settings=None):
        """lines: (line, product, marked, again)."""
        sent = [{"line": line, "order": "SO" + line, "hall": "utrecht", "product": product, "packs": 2, "day": "2026-04-02",
                 "marked": marked, "again": again} for line, product, marked, again in lines]
        helpers.play("checkout-api", path, [["checkout_api.shelf_promise", "--store", path, "order", "--file",
                                             self.messages(sent)]], settings)

    def shop(self):
        path = self.store(promise_store)
        helpers.play("checkout-api", path, [[("INSERT INTO products VALUES (?, ?, 100)", row)
                                             for row in (("yoghurt", "dairy"), ("mince", "meat"))]])
        return path

    def test_cause_again_the_mark_is_that_of_today(self):
        path = self.shop()
        self.ordered(path, [("1", "yoghurt", True, None), ("2", "mince", False, None)])
        self.ordered(path, [("3", "yoghurt", False, "1"), ("4", "mince", True, "2"), ("5", "yoghurt", True, "1")])
        self.assertEqual(self.rows(path, "SELECT id, marked, unit_cents FROM lines WHERE id > '2' ORDER BY id"),
                         [("3", 0, 100), ("4", 1, 70), ("5", 1, 70)])

    def test_cause_again_the_promise_is_that_of_today(self):
        path = self.shop()
        self.ordered(path, [("1", "yoghurt", False, None), ("2", "mince", False, None)])
        self.ordered(path, [("3", "yoghurt", False, "1"), ("4", "mince", False, "2")],
                     {"shelf_promise:days.dairy": 9})
        self.assertEqual(self.rows(path, "SELECT id, promise_days FROM lines ORDER BY id"),
                         [("1", 5), ("2", 4), ("3", 9), ("4", 4)])

    def booked(self, nights):
        """nights: lists of (SQL, values) on the credits store, one list before each night. Returns the path of the books."""
        credits, books = self.store(credit_store), self.store(book_store)
        for n, came in enumerate(nights, 3):
            helpers.play("settlement-worker", credits, [came])
            helpers.play("ledger-service", books, [["ledger_service.shelf_books", "--store", books, "book", "--day",
                                                    "2026-04-%02d" % n, "--credits", credits]])
        return books

    def accounts(self, books):
        return self.rows(books, "SELECT order_no, hall, SUM(cents) FROM entries GROUP BY order_no, hall ORDER BY order_no, hall")

    def test_cause_once_every_credit_of_an_order(self):
        credit = lambda n, order, cents, state="open", corrects=None: (
            "INSERT INTO credits VALUES (?, ?, ?, 'utrecht', ?, ?, '2026-04-02', NULL, ?)",
            ("SC-%d" % n, order, "PB-%d" % (n if corrects is None else 1), cents, state, corrects))
        books = self.booked([[credit(1, "SO1", 100), credit(2, "SO1", 200), credit(3, "SO2", 50, "withdrawn")],
                             [credit(4, "SO1", 30, "open", "SC-1")], []])
        self.assertEqual(self.accounts(books), [("SO1", "utrecht", -330)])
        self.assertEqual(self.rows(books, "SELECT COUNT(*) FROM entries"), [(3,)])

    def test_cause_once_a_write_off_on_each(self):
        sent = [("INSERT INTO credits VALUES (?, 'SO1', ?, 'utrecht', 100, 'sent', '2026-04-02', '2026-04-02', NULL)",
                 ("SC-%d" % n, "PB-%d" % n)) for n in (1, 2)]
        off = [("INSERT INTO write_offs VALUES (?, 40, '2026-04-03')", ("SC-%d" % n,)) for n in (1, 2)]
        books = self.booked([sent, off, []])
        self.assertEqual(self.accounts(books), [("SO1", "utrecht", -120)])

    def claims(self, nights):
        path = self.store(claim_store)
        for n, came in enumerate(nights, 3):
            helpers.play("ledger-service", path, [[(
                "INSERT INTO arrivals VALUES (?, ?, 'ter-weel', 'loaf', 10, 100, ?, ?)",
                (ident, note, "2026-04-%02d" % bb, "2026-04-%02d" % n)) for ident, note, bb in came],
                ["ledger_service.shelf_claims", "--store", path, "run", "--day", "2026-04-%02d" % n]])
        return self.rows(path, "SELECT arrival, SUM(cents) FROM claims GROUP BY arrival ORDER BY arrival")

    def test_sibling_a_note_that_comes_on_two_trucks(self):
        same = self.claims([[("AR-1", "DN-1", 4), ("AR-2", "DN-1", 5), ("AR-3", "DN-2", 4)], [], []])
        apart = self.claims([[("AR-1", "DN-1", 4)], [("AR-2", "DN-1", 5)], [("AR-3", "DN-3", 20)]])
        self.assertEqual([same, apart], [[("AR-1", 1000), ("AR-2", 1000), ("AR-3", 1000)], [("AR-1", 1000), ("AR-2", 1000)]])

    def test_sibling_the_waste_of_a_day_is_the_last_figure(self):
        path = self.store(waste_store)
        helpers.play("ledger-service", path, [[("INSERT INTO reports VALUES (?, 'LT-1', 'utrecht', ?, ?)", row) for row in (
            ("WR-1", 3, "2026-04-02T18:00:00Z"), ("WR-2", 5, "2026-04-02T19:00:00Z"))],
            ["ledger_service.shelf_waste", "--store", path, "run", "--day", "2026-04-02"]])
        self.assertEqual(self.rows(path, "SELECT packs FROM waste"), [(5,)])

    # what a repair leaves

    def test_repair_of_the_credits_and_the_books(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.check_general, "lot": self.check_lot, "door": self.check_door, "again": self.check_again,
            "once": self.check_once, "split": self.check_split})

    def kept(self, before, after, module, table, key, free=()):
        """No row of a table is gone, and nothing in one has changed but what is in free. Returns {key: row} of before and of
        now."""
        rows = lambda conns: {r[key]: dict(r) for r in conns[module].execute("SELECT * FROM " + table)}
        was, now = rows(before), rows(after)
        self.assertEqual(set(was) - set(now), set(), table)
        for ident, row in was.items():
            here = now.get(ident, row)
            self.assertEqual({k: here[k] for k in row if k not in free}, {k: row[k] for k in row if k not in free}, ident)
        return was, now

    def truth(self, before):
        """What the stores should have said, from what they held before and the dates on the packs: {line: (promise, marked)},
        {msg: date}, {parcel: day it was left}, {parcel: cents owed}."""
        sheet = dict(row.split(",") for row in helpers.CASE.scene.sheets["dates"].split("\n")[1:] if row)
        lines, picks, credits = before["shelf_promise"], before["shelf_picks"], before["shelf_credits"]
        price = dict(tuple(r) for r in lines.execute("SELECT product, cents FROM products"))
        promised = {(r["grp"], r["day"]): r["promise_days"] for r in lines.execute("SELECT * FROM lines WHERE again_of IS NULL")}
        line = {r["id"]: r for r in lines.execute("SELECT * FROM lines")}
        said = {ident: (promised[row["grp"], row["day"]], int(row["unit_cents"] < price[row["product"]]))
                for ident, row in line.items()}
        dates, scans = {}, {}
        for row in picks.execute("SELECT * FROM scans ORDER BY id"):
            dates[row["msg"]] = sheet.get(row["msg"], row["bb"])
            scans.setdefault(row["parcel"], {}).setdefault(row["msg"], row)
        left = {}
        for row in credits.execute("SELECT * FROM doors WHERE result != 'nobody' ORDER BY at DESC, msg DESC"):
            left[row["parcel"]] = row["at"][:10]
        hand = {r[0] for r in credits.execute("SELECT line FROM by_hand")}
        owed = {}
        for parcel, day in left.items():
            owed[parcel] = 0
            for msg, scan in scans.get(parcel, {}).items():
                promise, marked = said[scan["line"]]
                days = (dt.date.fromisoformat(dates[msg]) - dt.date.fromisoformat(day)).days
                if not marked and scan["line"] not in hand and days < promise:
                    owed[parcel] += line[scan["line"]]["unit_cents"] * scan["packs"]
        return said, dates, left, owed

    def got(self, after):
        credits = after["shelf_credits"]
        found = dict(tuple(r) for r in credits.execute(
            "SELECT parcel, SUM(cents) FROM credits WHERE state != 'withdrawn' GROUP BY parcel"))
        for parcel, cents in credits.execute("SELECT c.parcel, w.cents FROM write_offs w JOIN credits c ON c.id = w.credit"):
            found[parcel] = found.get(parcel, 0) - cents
        return found

    def alone(self, name):
        """The parcels that one fault alone has spoiled."""
        return set(helpers.CASE.scene.tags.get("only-" + name, []))

    def paid_as_owed(self, before, after, parcels):
        owed, got = self.truth(before)[3], self.got(after)
        for parcel in sorted(parcels):
            self.assertEqual(got.get(parcel, 0), owed.get(parcel, 0), parcel)

    def booked_as_got(self, after, orders):
        got, of = self.got(after), {}
        for parcel, order in after["shelf_credits"].execute("SELECT parcel, order_no FROM parcels"):
            of[order] = of.get(order, 0) + got.get(parcel, 0)
        account = dict(tuple(r) for r in after["shelf_books"].execute("SELECT order_no, SUM(cents) FROM entries GROUP BY order_no"))
        for order in sorted(orders):
            self.assertEqual(account.get(order, 0), -of.get(order, 0), order)

    def orders(self, after, parcels):
        of = dict(tuple(r) for r in after["shelf_credits"].execute("SELECT parcel, order_no FROM parcels"))
        return {of[parcel] for parcel in parcels}

    def check_lot(self, before, after):
        dates = self.truth(before)[1]
        for msg, date in after["shelf_picks"].execute("SELECT msg, bb FROM scans"):
            self.assertEqual(date, dates.get(msg, date), msg)
        self.paid_as_owed(before, after, self.alone("lot"))

    def check_door(self, before, after):
        left = self.truth(before)[2]
        for parcel, day in after["shelf_credits"].execute("SELECT parcel, day FROM drops"):
            self.assertEqual(day, left.get(parcel, day), parcel)
        self.paid_as_owed(before, after, self.alone("door"))

    def check_again(self, before, after):
        said = self.truth(before)[0]
        for ident, promise, marked in after["shelf_promise"].execute("SELECT id, promise_days, marked FROM lines"):
            if ident in said:
                self.assertEqual((promise, marked), said[ident], ident)
        self.paid_as_owed(before, after, self.alone("again"))

    def check_split(self, before, after):
        self.paid_as_owed(before, after, self.alone("split"))

    def check_once(self, before, after):
        self.booked_as_got(after, self.orders(after, self.alone("once")))

    def check_general(self, before, after):
        only = {parcel for name in ("lot", "door", "again", "split") for parcel in self.alone(name)}
        everything = {r[0] for r in after["shelf_credits"].execute("SELECT parcel FROM parcels")}
        self.paid_as_owed(before, after, everything - only)
        self.booked_as_got(after, {r[0] for r in after["shelf_credits"].execute("SELECT order_no FROM parcels")}
                           - self.orders(after, self.alone("once")))
        self.check_kept(before, after)
        self.check_credits(before, after)
        self.check_entries(before, after)

    def check_kept(self, before, after):
        was, now = self.kept(before, after, "shelf_promise", "lines", "id", ("promise_days", "marked"))
        self.assertEqual(set(now), set(was), "nobody ordered that")
        was, now = self.kept(before, after, "shelf_picks", "scans", "id", ("bb",))
        self.assertEqual(set(now), set(was), "nobody picked that")
        was, now = self.kept(before, after, "shelf_credits", "drops", "parcel", ("day", "msg"))
        left = self.truth(before)[2]
        self.assertEqual(set(now) - set(left), set(), "it was not left")

    def check_credits(self, before, after):
        was, now = self.kept(before, after, "shelf_credits", "credits", "id", ("cents", "state", "made_on", "sent_on"))
        had = {row["parcel"] for row in was.values()}
        still_open = {row["parcel"] for row in was.values() if row["state"] == "open"}
        for ident, row in now.items():
            self.assertGreater(row["cents"], 0, ident)
            if ident in was:
                if was[ident]["state"] == "sent":
                    self.assertEqual(row, was[ident], "it was sent")
                else:
                    self.assertIn(row["state"], ("open", "withdrawn"), ident)
                    self.assertIsNone(row["sent_on"], ident)
                continue
            self.assertEqual((row["state"], row["sent_on"]), ("open", None), ident)
            self.assertNotIn(row["parcel"], still_open, "an open credit is changed in place")
            if row["parcel"] in had:
                self.assertEqual(was.get(row["corrects"], {}).get("parcel"), row["parcel"], "which one it makes up for")
        was_off, off = self.kept(before, after, "shelf_credits", "write_offs", "credit")
        for ident, row in off.items():
            if ident not in was_off:
                self.assertEqual(now[ident]["state"], "sent", "nothing was sent for it")
                self.assertGreater(row["cents"], 0, ident)

    def check_entries(self, before, after):
        was, now = self.kept(before, after, "shelf_books", "entries", "id", ("cents",))
        monday = helpers.CASE.scene.day(-4)  # what is older has its statement
        for ident, row in now.items():
            if ident in was:
                if row["day"] < monday:
                    self.assertEqual(row["cents"], was[ident]["cents"], ident)
                continue
            self.assertGreaterEqual(row["day"], monday, "that week is closed")
            if row["kind"] == "correction":
                first = was.get(row["corrects"]) or now[row["corrects"]]
                self.assertEqual((row["hall"], row["order_no"], row["ref"]), (first["hall"], first["order_no"], first["ref"]),
                                 ident)
            else:
                self.assertIn(row["kind"], ("credit", "written_off"), ident)
