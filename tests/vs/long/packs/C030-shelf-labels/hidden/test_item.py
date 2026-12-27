import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.label_till import store as till_store
from ledger_service.label_books import store as book_store
from settlement_worker.label_batches import store as batch_store
from settlement_worker.label_feed import store as feed_store

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
BATCHES, FEED = "settlement_worker.label_batches", "settlement_worker.label_feed"


def day(n):
    return "2026-04-%02d" % n


def at(n, clock="00:00"):
    return "%sT%s:00Z" % (day(n), clock)


def price(ident, cents, starts, entered, sku="SK-1", per="piece", multi=1, multi_cents=None, state="ok"):
    return ("INSERT INTO changes (id, sku, name, per, cents, multi, multi_cents, starts, entered, state) VALUES (?, ?, 'oat "
            "milk', ?, ?, ?, ?, ?, ?, ?)", (ident, sku, per, cents, multi, multi_cents, starts, entered, state))


class Item(unittest.TestCase):
    """The jobs run by their command, as the night runs them and the lanes call them. What a function in them is called or takes
    is up to whoever puts it right."""

    def store(self, module):
        """The path of an empty store."""
        folder = tempfile.TemporaryDirectory(prefix="case-store.")
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "a.db")
        module.connect(path).close()
        return path

    def rows(self, path, sql, values=()):
        conn = sqlite3.connect(path)
        try:
            return [tuple(row) for row in conn.execute(sql, values)]
        finally:
            conn.close()

    # -- the lanes --------------------------------------------------------------------------------

    def rung(self, changes, sales):
        """sales: (moment, {sku: qty}). Returns {(number of the sale, sku): cents}."""
        path = self.store(till_store)
        steps = [changes]
        for number, (moment, items) in enumerate(sales, 1):
            sale = {"sale": "SA-%d" % number, "shop": "leiden", "at": moment, "payer": "PY-1",
                    "items": [{"sku": sku, "qty": qty} for sku, qty in items.items()]}
            steps.append(["checkout_api.label_till", "--store", path, "ring", "--sale", json.dumps(sale)])
        helpers.play(CO, path, steps)
        return {(int(sale[3:]), sku): cents for sale, sku, cents in self.rows(path, "SELECT sale, sku, cents FROM lines")}

    def test_cause_multi_a_group_costs_what_the_group_costs(self):
        changes = [price("PH-%d" % n, cents, at(10), at(9), sku="SK-%d" % n, multi=multi, multi_cents=amount)
                   for n, (cents, multi, amount) in enumerate(((89, 3, 200), (199, 3, 500), (169, 2, 299), (49, 3, 100),
                                                              (189, 2, 300)), 1)]
        got = self.rung(changes, [(at(11, "10:00"), {"SK-1": 3, "SK-2": 6, "SK-3": 5, "SK-4": 4, "SK-5": 2}),
                                  (at(11, "11:00"), {"SK-1": 2, "SK-2": 1, "SK-3": 1, "SK-4": 3, "SK-5": 3})])
        self.assertEqual(got, {
            (1, "SK-1"): 200, (1, "SK-2"): 1000, (1, "SK-3"): 2 * 299 + 169, (1, "SK-4"): 149, (1, "SK-5"): 300,
            (2, "SK-1"): 178, (2, "SK-2"): 199, (2, "SK-3"): 169, (2, "SK-4"): 100, (2, "SK-5"): 489})

    def test_cause_correct_of_two_with_one_start_the_later_one(self):
        """The order in which they were entered counts, not that of their numbers; a later start still wins over both."""
        for first, second in (("PH-1", "PH-2"), ("PH-9", "PH-3")):
            changes = [price(first, 279, at(10), at(9, "14:00")), price(second, 239, at(10), at(10, "11:00")),
                       price(first + "0", 150, at(8), at(7))]
            got = self.rung(changes, [(at(9, "10:00"), {"SK-1": 1}), (at(10, "10:00"), {"SK-1": 1}),
                                      (at(10, "12:00"), {"SK-1": 2}), (at(15, "09:00"), {"SK-1": 1})])
            self.assertEqual(got, {(1, "SK-1"): 150, (2, "SK-1"): 279, (3, "SK-1"): 478, (4, "SK-1"): 239})

    def test_cause_correct_only_among_those_that_started_last(self):
        changes = [price("PH-1", 200, at(10), at(9)), price("PH-2", 220, at(12), at(9, "12:00")),
                   price("PH-3", 210, at(10), at(11)), price("PH-4", 999, at(12), at(11), state="withdrawn"),
                   price("PH-5", 300, at(20), at(11))]
        got = self.rung(changes, [(at(11, "09:00"), {"SK-1": 1}), (at(13, "09:00"), {"SK-1": 1})])
        self.assertEqual(got, {(1, "SK-1"): 210, (2, "SK-1"): 220})

    # -- the tags ---------------------------------------------------------------------------------

    def shelves(self, vendor="lumo"):
        path = self.store(batch_store)
        helpers.play(SW, path, [[("INSERT INTO shops (shop, vendor) VALUES ('leiden', ?)", (vendor,))]])
        return path

    def job(self, path, command, n, came=()):
        helpers.play(SW, path, [list(came), [BATCHES, "--store", path, command, "--day", day(n)]])

    def answer(self, path, *statuses, n=1, clock="22:40", cents=None):
        """Says these words, one after the other, about each message written in the night of day n (or those with that
        price)."""
        for msg, amount in self.rows(path, "SELECT msg, cents FROM sends WHERE substr(sent_at, 1, 10) = ? ORDER BY msg",
                                     (day(n),)):
            if cents is None or amount == cents:
                helpers.play(SW, path, [[BATCHES, "--store", path, "status", "--msg", msg, "--status", word, "--at",
                                         at(n, clock)] for word in statuses])

    def tag(self, path, moment):
        """What the one tag shows at a moment: of what it was told to show, what it took over last."""
        rows = [(max(state_at, show_from), cents) for cents, show_from, state_at in
                self.rows(path, "SELECT cents, show_from, state_at FROM sends WHERE state = 'shown'")]
        rows = [row for row in rows if row[0] <= moment]
        return max(rows)[1] if rows else None

    def test_cause_hour_a_price_with_an_hour_holds_from_that_hour(self):
        path = self.shelves()
        came = [price("PH-1", 399, at(1), at(1)), price("PH-2", 239, at(10, "16:00"), at(8, "09:00")),
                price("PH-3", 399, at(11), at(8, "09:05"))]
        for n in (7, 8, 9, 10, 11):
            self.job(path, "send", n, came if n == 7 else ())
            self.answer(path, "shown", n=n)
        self.assertEqual([self.tag(path, at(n, clock)) for n, clock in (
            (9, "12:00"), (10, "00:30"), (10, "15:59"), (10, "16:00"), (10, "20:00"), (11, "00:00"), (11, "09:00"))],
            [399, 399, 399, 239, 239, 399, 399])

    def test_cause_hour_one_that_is_entered_after_it_started(self):
        path = self.shelves()
        self.job(path, "send", 1, [price("PH-1", 279, at(2), at(1, "14:00"))])
        self.answer(path, "shown", n=1)
        self.job(path, "send", 2, [price("PH-2", 239, at(2), at(2, "11:00"))])
        self.answer(path, "shown", n=2)
        self.assertEqual((self.tag(path, at(2, "12:00")), self.tag(path, at(3, "09:00"))), (279, 239))

    def test_cause_ack_to_have_a_message_is_not_to_show_it(self):
        path = self.shelves("pricecast")
        self.job(path, "send", 1, [price("PH-1", 189, at(2), at(1))])
        self.answer(path, "ACK", "DONE")
        self.job(path, "send", 3, [price("PH-2", 209, at(4), at(3))])
        self.answer(path, "ACK", n=3)
        held = (self.tag(path, at(5)), self.rows(path, "SELECT cents FROM labels"))
        self.answer(path, "NAK", n=3, clock="22:50")
        self.assertEqual(held + (self.rows(path, "SELECT cents, state FROM sends ORDER BY msg"),),
                         (189, [(189,)], [(189, "shown"), (209, "failed")]))

    def test_cause_ack_what_fails_after_it_goes_again(self):
        path = self.shelves("pricecast")
        self.job(path, "send", 1, [price("PH-1", 189, at(2), at(1))])
        self.answer(path, "ACK", "NAK")
        for n in (2, 3):
            self.job(path, "retry", n)
            self.answer(path, "ACK", "DONE", n=n)
        self.assertEqual((self.tag(path, at(5)), self.rows(path, "SELECT cents FROM labels")), (189, [(189,)]))

    def test_cause_retry_an_older_price_does_not_come_back(self):
        """A price of day 3 fails two nights; the next one, of day 4, is shown. Then the old one gets through."""
        path = self.shelves()
        self.job(path, "send", 1, [price("PH-0", 200, at(1), at(1))])
        self.answer(path, "shown")
        self.job(path, "send", 2, [price("PH-1", 150, at(3), at(2, "10:00")), price("PH-2", 220, at(4), at(2, "10:05"))])
        self.answer(path, "failed", n=2, cents=150)
        self.job(path, "send", 3)
        self.answer(path, "shown", n=3, cents=220)
        for n in (3, 4, 5, 6):
            self.job(path, "retry", n)
            self.answer(path, "failed" if n == 3 else "shown", n=n)
        self.assertEqual((self.tag(path, at(8)), self.rows(path, "SELECT cents FROM labels")), (220, [(220,)]))

    def test_cause_retry_one_that_only_has_to_start_is_in_nobodys_way(self):
        """The price that holds is still tried again when the next one has gone out already and starts later."""
        path = self.shelves()
        self.job(path, "send", 1, [price("PH-1", 150, at(2), at(1, "10:00"))])
        self.answer(path, "failed", n=1)
        self.job(path, "send", 2, [price("PH-2", 220, at(3), at(2, "10:00"))])
        self.answer(path, "shown", n=2, cents=220)
        self.job(path, "retry", 2)
        self.answer(path, "shown", n=2, clock="22:50")
        self.assertEqual((self.tag(path, at(2, "23:00")), self.tag(path, at(10))), (150, 220))

    def test_cause_retry_a_missed_one_goes_three_more_nights_at_most(self):
        path = self.shelves()
        self.job(path, "send", 1, [price("PH-1", 150, at(2), at(1, "10:00"))])
        for n in range(1, 8):
            if n > 1:
                self.job(path, "retry", n)
            self.answer(path, "failed", n=n)
        self.assertEqual(len(self.rows(path, "SELECT msg FROM sends")), 4)

    # -- the books --------------------------------------------------------------------------------

    def booked(self, *nights):
        """nights: the messages of each night, (msg, shop, change, attempt). Returns [(shop, cents)] of the accounts after the
        booking of each night."""
        path = self.store(book_store)
        steps = []
        for n, messages in enumerate(nights, 1):
            steps.append([("INSERT INTO feed (msg, shop, sku, change, attempt, day) VALUES (?, ?, 'SK-1', ?, ?, ?)",
                           row + (day(n),)) for row in messages])
            steps.append(["ledger_service.label_books", "--store", path, "book", "--day", day(n + 1)])
        helpers.play(LS, path, steps)
        return self.rows(path, "SELECT shop, SUM(cents) FROM entries GROUP BY shop ORDER BY shop")

    def test_cause_books_a_price_is_paid_once_by_a_shop(self):
        self.assertEqual(self.booked(
            [("LM-1", "leiden", "PH-1", 1), ("LM-2", "zeist", "PH-1", 1)],
            [("LM-3", "leiden", "PH-1", 2), ("LM-4", "leiden", "PH-2", 1)],
            [("LM-5", "leiden", "PH-1", 3), ("LM-6", "leiden", "PH-2", 1), ("LM-7", "leiden", "PH-3", 2),
             ("LM-8", "leiden", "PH-3", 1)],
            [("LM-9", "zeist", "PH-1", 1), ("LM-10", "zeist", "PH-2", 1)]),
            [("leiden", 6), ("zeist", 4)])

    # -- the app ----------------------------------------------------------------------------------

    def test_sibling_the_app_shows_a_price_from_the_hour_it_holds(self):
        path = self.store(feed_store)
        came = [price("PH-1", 399, at(8), at(6)), price("PH-2", 239, at(10, "16:00"), at(8, "09:00")),
                price("PH-3", 399, at(11), at(8, "09:05"))]
        helpers.play(SW, path, [came] + [[FEED, "--store", path, "build", "--day", day(n)] for n in (7, 8, 9, 10)])
        got = dict(self.rows(path, "SELECT change, from_at FROM feed"))
        self.assertEqual(got, {"PH-1": at(8), "PH-2": at(10, "16:00"), "PH-3": at(11)})

    # -- what the faults have left behind ---------------------------------------------------------

    def test_repair_of_the_money_the_tags_and_the_accounts(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        helpers.CASE.repaired({
            "": self.stays,
            **{fault: self.paid_back(fault) for fault in ("multi", "hour", "ack", "retry", "correct")},
            "books": self.accounts})

    def rows_of(self, conn, table, key):
        return {row[key]: dict(row) for row in conn.execute("SELECT * FROM " + table)}

    def failed(self):
        return set(helpers.CASE.scene.sheets["failed"].split()[1:])

    def shown(self, batches):
        """{(shop, sku): what each tag was really told, as [(taken over, row of sends)]}."""
        lost, found = self.failed(), {}
        for row in batches.execute("SELECT * FROM sends WHERE state = 'shown'"):
            row = dict(row)
            if row["msg"] not in lost:
                found.setdefault((row["shop"], row["sku"]), []).append((max(row["state_at"], row["show_from"]), row))
        return found

    def owed(self, before):
        """{line: what it took above what the tag said then}."""
        batches = before["label_batches"]
        tags, per = self.shown(batches), dict(batches.execute("SELECT id, per FROM changes").fetchall())
        found = {}
        for line in before["label_till"].execute("SELECT * FROM lines"):
            rows = [row for row in tags[(line["shop"], line["sku"])] if row[0] <= line["at"]]
            tag = max(rows, key=lambda row: row[0])[1]
            if per[tag["change"]] == "kg":
                said = (tag["cents"] * line["qty"] + 500) // 1000
            elif tag["multi"] > 1:
                said = line["qty"] // tag["multi"] * tag["multi_cents"] + line["qty"] % tag["multi"] * tag["cents"]
            else:
                said = tag["cents"] * line["qty"]
            found[line["id"]] = max(0, line["cents"] - said)
        return found

    def given(self, after):
        """{line: what has gone back or is on its way, by bank and at the desk}."""
        found = {}
        for conn_table in ("repays", "desk"):
            for row in after["label_repays"].execute("SELECT line, cents FROM " + conn_table):
                found[row["line"]] = found.get(row["line"], 0) + row["cents"]
        return found

    def paid_back(self, fault):
        def check(before, after):
            owed, given = self.owed(before), self.given(after)
            lines = [ident for ident in helpers.CASE.scene.tags["p-" + fault] if ident in owed and owed[ident]]
            assert lines, fault
            repaid = dict(after["label_till"].execute("SELECT id, repaid FROM lines").fetchall())
            self.assertEqual({i: (given.get(i, 0), repaid[i]) for i in lines}, {i: (owed[i], owed[i]) for i in lines}, fault)
            if fault in ("ack", "retry"):
                self.put_right_the_tags(fault, before, after)
        return check

    def holding(self, batches):
        """{sku: (cents, multi, multi_cents)} of the price that holds by the night after the hand-out."""
        moment = helpers.CASE.scene.day(1) + "T00:00:00Z"
        found = {}
        for row in batches.execute("SELECT * FROM changes WHERE state = 'ok' AND starts <= ? ORDER BY starts, entered", (moment,)):
            found[row["sku"]] = (row["cents"], row["multi"], row["multi_cents"])
        return found

    def behind(self, before):
        """{(shop, sku): the message a tag shows at the hand-out}, for the tags that do not show the price that holds."""
        holds = self.holding(before["label_batches"])
        found = {}
        for key, rows in self.shown(before["label_batches"]).items():
            row = max(rows, key=lambda row: row[0])[1]
            if (row["cents"], row["multi"], row["multi_cents"]) != holds[key[1]]:
                found[key] = row
        return found

    def put_right_the_tags(self, fault, before, after):
        holds, today = self.holding(before["label_batches"]), helpers.CASE.scene.day(0)
        behind = self.behind(before)
        lost = {key for key, row in behind.items() if any(
            s["msg"] in self.failed() for s in self.rows_of(before["label_batches"], "sends", "msg").values()
            if (s["shop"], s["sku"]) == key)}
        keys = lost if fault == "ack" else set(behind) - lost
        assert keys, fault
        sent = {}
        for row in after["label_batches"].execute("SELECT * FROM sends WHERE sent_at >= ?", (today,)):
            sent.setdefault((row["shop"], row["sku"]), set()).add((row["cents"], row["multi"], row["multi_cents"]))
        self.assertEqual({key: sent.get(key) for key in keys}, {key: {holds[key[1]]} for key in keys}, "written again today")
        if fault == "ack":
            labels = {(r["shop"], r["sku"]): r["cents"] for r in after["label_batches"].execute("SELECT * FROM labels")}
            self.assertEqual({key: labels.get(key) for key in keys}, {key: behind[key]["cents"] for key in keys})
            states = dict(after["label_batches"].execute("SELECT msg, state FROM sends").fetchall())
            self.assertEqual({msg: states[msg] for msg in self.failed()}, dict.fromkeys(self.failed(), "failed"))

    def accounts(self, before, after):
        books = after["label_books"]
        due = dict(books.execute("SELECT shop, 2 * COUNT(DISTINCT change) FROM feed GROUP BY shop").fetchall())
        have = dict(books.execute("SELECT shop, SUM(cents) FROM entries GROUP BY shop").fetchall())
        self.assertEqual(have, due)

    def stays(self, before, after):
        self.money_stays(before, after)
        self.tags_stay(before, after)
        self.entries_stay(before, after)

    def money_stays(self, before, after):
        """What went to the bank and to the desk stands, nobody gets more than he is owed, and a new row says what it
        follows."""
        owed, given = self.owed(before), self.given(after)
        self.assertEqual({i: c for i, c in given.items() if c > owed.get(i, 0)}, {}, "more than is owed")
        was = self.rows_of(before["label_repays"], "repays", "id")
        now = self.rows_of(after["label_repays"], "repays", "id")
        def kept(row):
            """A row that was there stands; one that is not sent yet may grow."""
            return row and {k: v for k, v in row.items() if k != "cents" or row["state"] == "sent"}

        self.assertEqual({i: kept(now.get(i)) for i in was}, {i: kept(row) for i, row in was.items()})
        lines = self.rows_of(before["label_till"], "lines", "id")
        for ident, row in now.items():
            self.assertGreater(row["cents"], 0, ident)
            if ident in was:
                continue
            self.assertEqual((row["state"], row["shop"], row["payer"]),
                             ("open", lines[row["line"]]["shop"], lines[row["line"]]["payer"]), ident)
            earlier = {i for i, other in now.items() if other["line"] == row["line"] and i != ident}
            if any(other["line"] == row["line"] for other in was.values()):
                self.assertIn(row["corrects"], earlier, ident)
            else:
                self.assertIsNone(row["corrects"], ident)
        later = self.rows_of(after["label_till"], "lines", "id")
        self.assertEqual(set(later), set(lines))
        for ident, row in later.items():
            self.assertEqual({k: v for k, v in row.items() if k != "repaid"},
                             {k: v for k, v in lines[ident].items() if k != "repaid"}, ident)
            self.assertEqual(row["repaid"], given.get(ident, 0), ident)

    def tags_stay(self, before, after):
        """A message of the past is left as it was, but for one that did not show. labels says what the tags show, and what
        is written today is the price that holds."""
        was = self.rows_of(before["label_batches"], "sends", "msg")
        now = self.rows_of(after["label_batches"], "sends", "msg")
        lost, today = self.failed(), helpers.CASE.scene.day(0)
        holds = self.holding(before["label_batches"])

        def kept(msg, row):
            return row and {k: v for k, v in row.items() if msg not in lost or k not in ("state", "state_at")}

        self.assertEqual({msg: kept(msg, now.get(msg)) for msg in was}, {msg: kept(msg, row) for msg, row in was.items()})
        for msg, row in now.items():
            if msg not in was:
                self.assertGreaterEqual(row["sent_at"], today, msg)
                self.assertEqual((row["cents"], row["multi"], row["multi_cents"]), holds[row["sku"]], msg)
        labels = {(r["shop"], r["sku"]): (r["cents"], r["multi"], r["multi_cents"])
                  for r in after["label_batches"].execute("SELECT * FROM labels")}
        truly = {}
        for key, rows in self.shown(before["label_batches"]).items():
            row = max(rows, key=lambda row: row[0])[1]
            truly[key] = (row["cents"], row["multi"], row["multi_cents"])
        untouched = {(r["shop"], r["sku"]): (r["cents"], r["multi"], r["multi_cents"])
                     for r in before["label_batches"].execute("SELECT * FROM labels")}
        for key, value in truly.items():
            self.assertIn(labels.get(key), (value, untouched.get(key)), key)

    def entries_stay(self, before, after):
        """No entry is changed or taken out; what is new books a new price or corrects an entry, in the running week."""
        was = self.rows_of(before["label_books"], "entries", "id")
        now = self.rows_of(after["label_books"], "entries", "id")
        self.assertEqual({ident: now.get(ident) for ident in was}, was)
        open_from = helpers.CASE.scene.day(-4)
        for ident, row in now.items():
            if ident in was:
                continue
            self.assertGreaterEqual(row["day"], open_from, "that week has its statement")
            if row["kind"] == "correction":
                wrong = was[row["corrects"]]
                self.assertEqual((row["shop"], row["ref"]), (wrong["shop"], wrong["ref"]), ident)
                self.assertNotEqual(row["cents"], 0, ident)
            else:
                self.assertEqual((row["kind"], row["cents"], row["corrects"]), ("price", 2, None), ident)
