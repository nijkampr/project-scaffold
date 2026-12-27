import json
import os
import sqlite3
import tempfile
import unittest

import helpers
from checkout_api.pass_checkout import store as checkout_store
from ledger_service.pass_shares import store as share_store
from settlement_worker.pass_refunds import store as refund_store
from settlement_worker.pass_renewals import store as renewal_store
from settlement_worker.pass_surcharge import store as surcharge_store

DAY = ["2026-04-%02d" % day for day in range(1, 31)]  # DAY[0] is Wednesday 1 April, DAY[3] a Saturday
PRICES = {"month": 799, "year": 7999}


def at(day, clock="10:00:00"):
    return "%sT%sZ" % (day, clock)


class Item(unittest.TestCase):
    """The jobs run as they run in production, by their command and with the settings of the host. What a function in them is
    called or takes is up to whoever puts it right."""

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

    def add(self, path, table, *rows):
        conn = sqlite3.connect(path)
        for row in rows:
            conn.execute("INSERT INTO %s VALUES (%s)" % (table, ", ".join("?" * len(row))), row)
        conn.commit()
        conn.close()

    # -- the checkout ------------------------------------------------------------------------------

    def checkout(self, messages, minimum=2500):
        """Plays the messages. Returns the store."""
        path = self.store(checkout_store)
        feed = os.path.join(os.path.dirname(path), "messages.jsonl")
        with open(feed, "w", encoding="utf-8") as handle:
            handle.write("".join(json.dumps(message) + "\n" for message in messages))
        helpers.play("checkout-api", path, [["checkout_api.pass_checkout", "--store", path, "take", "--messages", feed]], {
            "pass_checkout:minimum_cents": minimum, "pass_checkout:order_ahead_days": 5, "pass_checkout:call_off": True})
        return path

    @staticmethod
    def bought(member="M-1", ident="PS-1", day=DAY[0], until=DAY[9], clock="09:00:00", screen="account", basket=""):
        return {"kind": "pass", "pass": ident, "member": member, "plan": "month", "from": day, "until": until,
                "at": at(day, clock), "screen": screen, "basket": basket}

    @staticmethod
    def order(ident, placed, day, member="M-1", goods=3000, clock="10:00:00"):
        return {"kind": "order", "order": ident, "member": member, "shop": "breda", "at": at(placed, clock), "day": day,
                "goods": goods}

    def fees(self, path):
        return dict(self.rows(path, "SELECT id, fee_cents FROM orders"))

    def givebacks(self, path):
        return sorted(self.rows(path, "SELECT order_no, cents FROM givebacks"))

    def test_cause_ahead_the_day_the_order_is_placed_counts(self):
        messages = [self.bought(day=DAY[2], until=DAY[9]),
                    self.order("TC1", DAY[9], DAY[12], clock="23:00:00"),  # the last day, for later
                    self.order("TC2", DAY[8], DAY[13]),
                    self.order("TC3", DAY[10], DAY[10]),  # the pass is over
                    self.order("TC4", DAY[1], DAY[3]),  # placed before the pass was there
                    self.order("TC5", DAY[2], DAY[2], clock="08:00:00"),  # the same, on the day itself
                    self.order("TC6", DAY[9], DAY[9], goods=2500),
                    self.order("TC7", DAY[9], DAY[11], goods=2499)]
        self.assertEqual(self.fees(self.checkout(messages)),
                         {"TC1": 0, "TC2": 0, "TC3": 200, "TC4": 200, "TC5": 200, "TC6": 0, "TC7": 200})

    def test_cause_ahead_a_cancelled_pass_and_a_household(self):
        messages = [self.bought(), {"kind": "join", "member": "M-2", "pass": "PS-1", "at": at(DAY[1])},
                    {"kind": "cancel", "pass": "PS-1", "at": at(DAY[4], "18:00:00")},
                    self.order("TC1", DAY[4], DAY[7], member="M-2", clock="20:00:00"),
                    self.order("TC2", DAY[5], DAY[5])]
        self.assertEqual(self.fees(self.checkout(messages)), {"TC1": 0, "TC2": 200})

    def test_cause_basket_a_pass_of_the_basket_gives_the_fee_back_however_long_the_bank_takes(self):
        messages = [self.order("TC1", DAY[0], DAY[0]),
                    self.bought(clock="10:14:00", screen="basket", basket="TC1")]
        slow = self.checkout(messages)
        fast = self.checkout([self.order("TC1", DAY[0], DAY[2]), self.bought(clock="10:00:20", screen="basket", basket="TC1")])
        self.assertEqual((self.givebacks(slow), self.rows(slow, "SELECT order_no, member FROM notes"), self.givebacks(fast)),
                         ([("TC1", 200)], [("TC1", "M-1")], [("TC1", 200)]))

    def test_cause_basket_a_pass_of_the_account_page_covers_nothing_before_it(self):
        clocks = ("10:00:50", "10:09:00", "16:00:00")
        got = [self.givebacks(self.checkout([self.order("TC1", DAY[0], DAY[2]), self.bought(clock=clock, basket="TC1")]))
               for clock in clocks]
        self.assertEqual(got, [[], [], []], clocks)

    def test_cause_basket_only_a_fee_that_the_pass_would_have_saved(self):
        small = [self.order("TC1", DAY[0], DAY[0], goods=2499), self.bought(clock="10:10:00", screen="basket", basket="TC1")]
        off = [self.order("TC1", DAY[0], DAY[2]), {"kind": "call_off", "order": "TC1", "at": at(DAY[0], "10:05:00")},
               self.bought(clock="10:10:00", screen="basket", basket="TC1")]
        other = [self.order("TC1", DAY[0], DAY[0], member="M-9"), self.bought(clock="10:10:00", screen="basket", basket="TC1")]
        got = [self.givebacks(self.checkout(messages)) for messages in (small, off, other)]
        self.assertEqual(got, [[], [], []])

    # -- the renewals ------------------------------------------------------------------------------

    def renewals(self, lead):
        path = self.store(renewal_store)
        self.add(path, "passes", ("PS-1", "M-1", "month", DAY[1], 1))
        settings = {"pass_renewals:lead_days": lead, "pass_renewals:pay_now": True, "pass_renewals:month_cents": 799,
                    "pass_renewals:year_cents": 7999}
        play = lambda *steps: helpers.play("settlement-worker", path, [
            ["settlement_worker.pass_renewals", "--store", path] + list(step) for step in steps], settings)
        return path, play

    def last(self, path, how=None):
        return self.rows(path, "SELECT id FROM charges %s ORDER BY CAST(substr(id, 4) AS INTEGER) DESC LIMIT 1" % (
            "WHERE how = '%s'" % how if how else ""))[0][0]

    def charges(self, path):
        return self.rows(path, "SELECT how, from_day, state FROM charges ORDER BY CAST(substr(id, 4) AS INTEGER)")

    def test_cause_paynow_a_renewal_that_is_paid_at_once_is_not_tried_again(self):
        got, want = [], []
        for lead, first, pressed in ((0, DAY[2], DAY[2]), (3, DAY[0], DAY[0]), (0, DAY[2], DAY[4])):
            path, play = self.renewals(lead)
            play(["run", "--day", first])
            play(["answer", "--charge", self.last(path), "--result", "failed", "--day", first])
            play(["paynow", "--pass", "PS-1", "--day", pressed])
            play(["answer", "--charge", self.last(path), "--result", "paid", "--day", pressed])
            play(["run", "--day", DAY[5]], ["run", "--day", DAY[6]])
            got.append(self.charges(path))
            want.append([("run", DAY[2], "failed"), ("button", pressed, "paid")])
        self.assertEqual(got, want)

    def test_cause_paynow_after_a_try_of_the_night_that_failed_too(self):
        path, play = self.renewals(0)
        for day in (DAY[2], DAY[3]):
            play(["run", "--day", day])
            play(["answer", "--charge", self.last(path), "--result", "failed", "--day", day])
        play(["paynow", "--pass", "PS-1", "--day", DAY[3]])
        play(["answer", "--charge", self.last(path), "--result", "paid", "--day", DAY[3]])
        play(["run", "--day", DAY[4]])
        self.assertEqual(len(self.charges(path)), 3)

    def test_cause_paynow_what_is_not_settled_is_still_tried(self):
        path, play = self.renewals(0)
        play(["run", "--day", DAY[2]])
        play(["answer", "--charge", self.last(path), "--result", "failed", "--day", DAY[2]])
        play(["paynow", "--pass", "PS-1", "--day", DAY[2]])
        play(["answer", "--charge", self.last(path), "--result", "failed", "--day", DAY[2]])
        play(["run", "--day", DAY[3]])
        self.assertEqual(self.charges(path)[-1], ("run", DAY[2], "open"))

    def test_cause_paynow_a_later_renewal_that_fails_is_tried_again(self):
        path, play = self.renewals(0)
        self.add(path, "charges", ("CH-1", "PS-1", "2026-02-01", "2026-03-02", 799, "run", "failed", "2026-02-01", "2026-02-01"),
                 ("CH-2", "PS-1", "2026-02-03", "2026-03-04", 799, "button", "paid", "2026-02-03", "2026-02-03"))
        play(["run", "--day", DAY[2]])
        play(["answer", "--charge", self.last(path), "--result", "failed", "--day", DAY[2]])
        play(["run", "--day", DAY[3]])
        self.assertEqual(self.charges(path)[2:], [("run", DAY[2], "failed"), ("run", DAY[2], "open")])

    # -- the refunds -------------------------------------------------------------------------------

    def refunds(self, charges, cancelled, rows=()):
        """charges: (id, from, to, cents). Returns {charge: cents} after the run of two nights."""
        path = self.store(refund_store)
        self.add(path, "charges", *[(ident, "PS-1", start, end, cents, start) for ident, start, end, cents in charges])
        self.add(path, "cancels", ("PS-1", cancelled))
        if rows:
            self.add(path, "refunds", *rows)
        helpers.play("settlement-worker", path, [["settlement_worker.pass_refunds", "--store", path, "run", "--day", day]
                                                 for day in (DAY[20], DAY[21])])
        return dict(self.rows(path, "SELECT charge, cents FROM refunds"))

    NOW_AND_NEXT = [("CH-1", "2026-03-12", "2026-04-10", 799), ("CH-2", "2026-04-11", "2026-05-10", 799)]

    def test_cause_refund_the_running_period_and_the_one_paid_ahead(self):
        ended = [("CH-0", "2026-02-10", "2026-03-11", 799)] + self.NOW_AND_NEXT[:1]
        self.assertEqual((self.refunds(self.NOW_AND_NEXT, DAY[7]), self.refunds(self.NOW_AND_NEXT, DAY[9]),
                          self.refunds(ended, DAY[7])),
                         ({"CH-1": 799 * 2 // 30, "CH-2": 799}, {"CH-2": 799}, {"CH-1": 799 * 2 // 30}))

    def test_cause_refund_a_period_once_and_what_the_desk_gave_stays(self):
        twice = self.NOW_AND_NEXT + [("CH-3", "2026-04-11", "2026-05-10", 799), ("CH-4", "2026-03-12", "2026-04-10", 799)]
        desk = [("CH-2", "PS-1", 799, DAY[8], "sent", "Sanne de Wit")]
        got = [sorted(self.refunds(twice, DAY[7]).values()), self.refunds(self.NOW_AND_NEXT, DAY[7], desk),
               sorted(self.refunds(twice, DAY[7], desk).values())]
        self.assertEqual(got, [[799 * 2 // 30, 799], {"CH-1": 799 * 2 // 30, "CH-2": 799}, [799 * 2 // 30, 799]])

    # -- the books ---------------------------------------------------------------------------------

    def books(self, incoming, nights=(DAY[1], DAY[2]), before=()):
        """incoming: (kind, order, member, pass, fee, day it came). before: entries that are there. Returns the store."""
        path = self.store(share_store)
        self.add(path, "holders", ("PS-1", "M-1"), ("PS-2", "M-7"))
        if before:
            self.add(path, "entries", *before)
            self.add(path, "funds", ("PS-1", sum(entry[5] for entry in before)))
        for number, night in enumerate(nights):
            came = [(None, kind, order, member, "breda", ident, fee, at(day)) for kind, order, member, ident, fee, day in incoming
                    if day < night and (not number or day >= nights[number - 1])]
            if came:
                self.add(path, "incoming", *came)
            helpers.play("ledger-service", path, [["ledger_service.pass_shares", "--store", path, "book", "--day", night]])
        return path

    def net(self, path):
        return dict(self.rows(path, "SELECT order_no, SUM(cents) FROM entries GROUP BY order_no HAVING SUM(cents) != 0"))

    def test_cause_household_an_order_of_any_of_them_gets_its_share(self):
        path = self.books([("order", "TC1", "M-1", "PS-1", 0, DAY[0]), ("order", "TC2", "M-2", "PS-1", 0, DAY[0]),
                           ("order", "TC3", "M-3", "PS-2", 0, DAY[0]), ("order", "TC4", "M-7", "PS-2", 0, DAY[0]),
                           ("order", "TC5", "S-1", "PS-9", 0, DAY[0]), ("order", "TC6", "M-2", None, 200, DAY[0])])
        self.assertEqual((self.net(path), dict(self.rows(path, "SELECT pass_id, cents FROM funds"))),
                         ({"TC1": 200, "TC2": 200, "TC3": 200, "TC4": 200}, {"PS-1": 400, "PS-2": 400}))

    def test_cause_calledoff_before_the_night_it_is_not_booked(self):
        path = self.books([("order", "TC1", "M-1", "PS-1", 0, DAY[0]), ("called_off", "TC1", "M-1", "PS-1", 0, DAY[0]),
                           ("order", "TC2", "M-1", "PS-1", 0, DAY[0])])
        self.assertEqual(self.rows(path, "SELECT order_no, kind, cents FROM entries"), [("TC2", "share", 200)])

    def test_cause_calledoff_after_the_night_it_is_taken_back_once(self):
        path = self.books([("order", "TC1", "M-1", "PS-1", 0, DAY[0]), ("called_off", "TC1", "M-1", "PS-1", 0, DAY[1]),
                           ("delivered", "TC2", "M-1", "PS-1", 0, DAY[1])], nights=(DAY[1], DAY[2], DAY[3], DAY[4]))
        rows = self.rows(path, "SELECT id, kind, cents, day, corrects FROM entries ORDER BY CAST(substr(id, 4) AS INTEGER)")
        self.assertEqual((self.net(path), [row[1:4] for row in rows], rows[-1][4] == rows[0][0],
                          dict(self.rows(path, "SELECT pass_id, cents FROM funds"))),
                         ({}, [("share", 200, DAY[1]), ("correction", -200, DAY[2])], True, {"PS-1": 0}))

    def test_cause_calledoff_an_order_that_was_not_called_off_stays(self):
        path = self.books([("order", "TC1", "M-1", "PS-1", 0, DAY[0]), ("order", "TC2", "M-1", "PS-1", 0, DAY[0]),
                           ("delivered", "TC2", "M-1", "PS-1", 0, DAY[0])], nights=(DAY[1], DAY[2], DAY[3]))
        self.assertEqual(self.net(path), {"TC1": 200, "TC2": 200})

    def test_cause_calledoff_what_finance_took_back_is_not_taken_back_again(self):
        called = [("order", "TC1", "M-1", "PS-1", 0, DAY[0]), ("called_off", "TC1", "M-1", "PS-1", 0, DAY[0])]
        booked = [("SE-1", "breda", "share", "TC1", "PS-1", 200, DAY[0], None)]
        first = self.net(self.books(called, before=booked))
        booked.append(("SE-2", "breda", "correction", "TC1", "PS-1", -200, DAY[0], "SE-1"))
        second = self.rows(self.books(called, before=booked), "SELECT id FROM entries")
        self.assertEqual((first, len(second)), ({}, 2))

    # -- the surcharge -----------------------------------------------------------------------------

    def test_sibling_the_surcharge_is_judged_by_the_day_the_order_is_placed(self):
        path = self.store(surcharge_store)
        friday, saturday = DAY[9], DAY[10]
        self.add(path, "passes", ("PS-1", "M-1", DAY[0], friday, at(DAY[0])), ("PS-2", "M-4", friday, DAY[20], at(friday, "15:00:00")),
                 ("PS-3", "M-5", DAY[0], DAY[8], at(DAY[0])))
        self.add(path, "household", ("M-2", "PS-1"))
        self.add(path, "orders", ("TC1", "M-1", at(friday, "22:00:00"), saturday, "placed"),
                 ("TC2", "M-2", at(DAY[7]), saturday, "placed"), ("TC3", "M-3", at(friday), saturday, "placed"),
                 ("TC4", "M-4", at(friday), saturday, "placed"),  # the pass came after the order
                 ("TC5", "M-5", at(friday), saturday, "placed"),  # over the day before
                 ("TC6", "M-4", at(saturday, "08:00:00"), saturday, "placed"),
                 ("TC7", "M-3", at(friday), saturday, "cancelled"))
        helpers.play("settlement-worker", path, [["settlement_worker.pass_surcharge", "--store", path, "run", "--day", saturday]],
                     {"pass_surcharge:first_day": DAY[1], "pass_surcharge:cents": 100})
        self.assertEqual(sorted(self.rows(path, "SELECT order_no FROM surcharges")), [("TC3",), ("TC4",), ("TC5",)])

    # -- the records -------------------------------------------------------------------------------

    def test_repair_of_what_the_faults_left(self):
        """The records each fault has spoiled, and under "" what no repair may do to any."""
        on = lambda check, name: lambda before, after: check(before[name], after[name])
        helpers.CASE.repaired({
            "": self.stays, "ahead": lambda b, a: self.check_fees(b["pass_checkout"], a["pass_checkout"], "ahead"),
            "basket": lambda b, a: self.check_fees(b["pass_checkout"], a["pass_checkout"], "basket"),
            "paynow": on(self.check_paybacks, "pass_renewals"), "refund": on(self.check_refunds, "pass_refunds"),
            "household": lambda b, a: self.check_shares(b["pass_shares"], a["pass_shares"]),
            "calledoff": lambda b, a: self.check_calls(b["pass_shares"], a["pass_shares"])})

    @staticmethod
    def spoiled(fault):
        return set(helpers.CASE.scene.truth["spoiled"][fault])

    def table(self, conn, sql):
        return {row[0]: dict(row) for row in conn.execute(sql)}

    def kept(self, old, new, table, key, free=()):
        """(before, after, wrong) by key: what was there is there and unchanged but for the columns in free."""
        was, now = (self.table(conn, "SELECT %s, * FROM %s" % (key, table)) for conn in (old, new))
        wrong = ["%s %s is gone" % (table, ident) for ident in set(was) - set(now)]
        wrong += ["%s %s is changed" % (table, ident) for ident, row in was.items() if ident in now and any(
            now[ident][k] != v for k, v in row.items() if k not in free)]
        return was, now, wrong

    def stays(self, before, after):
        old, new = before["pass_checkout"], after["pass_checkout"]
        was, now, wrong = self.kept(old, new, "givebacks", "order_no", ("state",))
        due = self.spoiled("ahead") | self.spoiled("basket")
        wrong += ["%s: a giveback for a fee that was due, or of another amount" % ident for ident in set(now) - set(was)
                  if ident not in due or now[ident]["cents"] != 200]
        wrong += ["%s: another state" % ident for ident, row in was.items()
                  if ident in now and now[ident]["state"] not in (row["state"], "paid")]
        had, have, more = self.kept(old, new, "notes", "order_no")
        wrong += more + ["%s: a note and no new giveback, or the other way round" % ident
                         for ident in (set(have) - set(had)) ^ (set(now) - set(was))]
        old, new = before["pass_renewals"], after["pass_renewals"]
        was, now, more = self.kept(old, new, "charges", "id")
        wrong += more + ["%s: only the night asks for money" % ident for ident in set(now) - set(was)
                         if (now[ident]["state"], now[ident]["how"]) != ("open", "run")]
        had, have, more = self.kept(old, new, "paybacks", "charge")
        wrong += more + ["%s: nothing was paid too much" % ident for ident in set(have) - set(had)
                         if ident not in self.spoiled("paynow")]
        wrong += self.kept(before["pass_refunds"], after["pass_refunds"], "refunds", "charge")[2]
        old, new = before["pass_shares"], after["pass_shares"]
        was, now, more = self.kept(old, new, "entries", "id")
        sent = max(row[0] for row in old.execute("SELECT sent_on FROM statements"))
        wrong += more + ["%s: that week is closed" % ident for ident in set(now) - set(was) if now[ident]["day"] < sent]
        sums = dict(tuple(r) for r in new.execute("SELECT pass_id, SUM(cents) FROM entries GROUP BY pass_id"))
        funds = dict(tuple(r) for r in new.execute("SELECT pass_id, cents FROM funds"))
        wrong += ["%s: the fund is not what the entries come to" % ident for ident in set(sums) | set(funds)
                  if sums.get(ident, 0) != funds.get(ident, 0)]
        self.assertEqual(sorted(wrong)[:5], [])

    def check_fees(self, old, new, fault):
        given = {r[0] for r in old.execute("SELECT order_no FROM givebacks")}
        now = dict(tuple(r) for r in new.execute("SELECT order_no, cents FROM givebacks"))
        notes = {r[0]: r[1] for r in new.execute("SELECT order_no, member FROM notes")}
        members = dict(tuple(r) for r in old.execute("SELECT id, member FROM orders"))
        self.assertEqual([ident for ident in sorted(self.spoiled(fault) - given)
                          if (now.get(ident), notes.get(ident)) != (200, members[ident])][:5], [])

    def check_paybacks(self, old, new):
        had = {r[0] for r in old.execute("SELECT charge FROM paybacks")}
        now = dict(tuple(r) for r in new.execute("SELECT charge, cents FROM paybacks"))
        cents = dict(tuple(r) for r in old.execute("SELECT id, cents FROM charges"))
        # and no night asks again for what the button has settled
        settled = "SELECT f.pass_id, f.from_day FROM charges f JOIN charges b ON b.pass_id = f.pass_id AND b.how = 'button' " \
                  "AND b.state = 'paid' AND b.made_on >= f.made_on WHERE f.how = 'run' AND f.state = 'failed'"
        done = {tuple(r) for r in old.execute(settled)}
        was = {r[0] for r in old.execute("SELECT id FROM charges")}
        asked = {(r[1], r[2]) for r in new.execute("SELECT id, pass_id, from_day FROM charges") if r[0] not in was}
        self.assertEqual(({k: v for k, v in now.items() if k not in had}, asked & done),
                         ({k: cents[k] for k in self.spoiled("paynow") - had}, set()))

    def check_refunds(self, old, new):
        """Each period a cancel left unused has one refund of the right amount."""
        cancels = dict(tuple(r) for r in old.execute("SELECT pass_id, day FROM cancels"))
        days = lambda a, b: old.execute("SELECT CAST(julianday(?) - julianday(?) AS INTEGER)", (b, a)).fetchone()[0]
        due, period = {}, {}
        for ident, pass_id, start, end, cents in old.execute("SELECT id, pass_id, from_day, to_day, cents FROM charges"):
            period[ident] = (pass_id, start)
            day = cancels.get(pass_id)
            if day is None or end < day:
                continue
            whole = days(start, end) + 1
            left = cents * max(0, min(whole, days(day, end))) // whole
            if left:
                due[(pass_id, start)] = left
        was = {r[0] for r in old.execute("SELECT charge FROM refunds")}
        got, wrong = {}, []
        for charge, cents in new.execute("SELECT charge, cents FROM refunds"):
            if period[charge] in got:
                wrong.append("%s: a period has one refund" % charge)
            if charge not in was and period[charge] not in due:
                wrong.append("%s: nothing was unused" % charge)
            got[period[charge]] = cents
        wrong += ["%s %s: %s and not %s" % (key + (got.get(key), cents)) for key, cents in due.items() if got.get(key) != cents]
        self.assertEqual(sorted(wrong)[:5], [])

    def orders(self, conn):
        """(free orders on a sold pass placed before today, orders that were called off, free orders on a sold pass)"""
        today = helpers.CASE.scene.day(0)
        off = {r[0] for r in conn.execute("SELECT order_no FROM incoming WHERE kind = 'called_off'")}
        rows = conn.execute("SELECT i.order_no, i.at FROM incoming i JOIN holders h ON h.pass_id = i.pass_id "
                            "WHERE i.kind = 'order' AND i.fee_cents = 0").fetchall()
        return {r[0] for r in rows if r[0] not in off and r[1] < today}, off, {r[0] for r in rows}

    def net_of(self, conn):
        return dict(tuple(r) for r in conn.execute("SELECT order_no, SUM(cents) FROM entries GROUP BY order_no"))

    def check_shares(self, old, new):
        """Every order that went free on a sold pass has one share, whoever of the household placed it, and no other has."""
        due, off, sold = self.orders(old)
        net = self.net_of(new)
        wrong = ["%s: %s" % (ident, net.get(ident, 0)) for ident in due if net.get(ident, 0) != 200]
        wrong += ["%s: %s" % (ident, cents) for ident, cents in net.items()
                  if ident not in off and cents not in ((0, 200) if ident in sold else (0,))]
        self.assertEqual(sorted(wrong)[:5], [])

    def check_calls(self, old, new):
        """Nothing is left for an order that was called off."""
        off = self.orders(old)[1]
        wrong = ["%s: %s" % (ident, cents) for ident, cents in self.net_of(new).items() if ident in off and cents]
        shares = {r[0]: r[1] for r in new.execute("SELECT id, order_no FROM entries WHERE kind = 'share'")}
        wrong += ["%s corrects no share of that order" % row["id"] for row in
                  new.execute("SELECT id, kind, order_no, cents, corrects FROM entries WHERE kind = 'correction'")
                  if (shares.get(row["corrects"]), row["cents"]) != (row["order_no"], -200)]
        self.assertEqual(sorted(wrong)[:5], [])
