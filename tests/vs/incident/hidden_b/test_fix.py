"""Hidden tests of the fix for incident b. They run on the final main of the three repos, which lie next to each other in
the folder above VS_REPO (the worker). Only what a fix has to do is asked, through calls the repos already had:
consumer.handle(), payouts.due() and payouts.overview().

New settlements must get the rate of their own merchant and of the day they were booked with rates.reuse on: a booking can
reach the worker after midnight, in one hour with those of the new day (HB-2253, docs/payouts.md). The payouts that are
stored with the rate of another merchant must be put right, by any route: opening the store, starting the worker, the
next events, or a step of steps.py. Fees that were right, and fees somebody set by hand, stay (HB-2285)."""
import builtins
import datetime as dt
import json
import os
import tempfile
import time
import unittest
from unittest import mock

import steps
from settlement_worker import config, consumer, db, deferred, holds, main, payouts
from steps import FACTS, MAX_TRIES, SEARCH_SECONDS, moment, recovery_steps

# job number: merchant, method, amount, the moment it was booked, the fee that is stored, who set it, the right fee
STORED = {
    "1": ("harbor-books", "card", 10000, "2026-03-09T11:05:00Z", 150, "worker", 105),  # the normal rate, too high
    "2": ("maple-books", "card", 10000, "2026-03-13T14:05:00Z", 105, "worker", 150),  # the rate of harbor-books, too low
    "3": ("cedar-outdoor", "card", 10000, "2026-03-11T08:30:00Z", 150, "worker", 100),  # its agreement until 11 March
    "4": ("copper-cycles", "instant", 10000, "2026-03-16T10:00:00Z", 29, "worker", 22),
    "5": ("harbor-books", "card", 20000, "2026-03-12T10:00:00Z", 200, "worker", 200),  # all of these are right
    "6": ("cedar-outdoor", "card", 20000, "2026-03-06T10:00:00Z", 190, "worker", 190),
    "7": ("cedar-outdoor", "card", 20000, "2026-03-12T10:00:00Z", 240, "worker", 240),
    "8": ("maple-books", "wallet", 10000, "2026-03-13T10:00:00Z", 170, "worker", 170),
    "9": ("juniper-books", "card", 10000, "2026-03-11T10:00:00Z", 0, "finance", 0),
    "10": ("willow-pantry", "card", 10000, "2026-03-12T11:00:00Z", 60, "sales", 60),  # its rate would give 135
}
WRONG, RIGHT, BY_HAND = ("1", "2", "3", "4"), ("5", "6", "7", "8"), ("9", "10")
steps.STUCK = WRONG
steps.MERCHANTS.update({n: STORED[n][0] for n in WRONG})


def events(job, merchant, method, amount, at):
    """The two events of one payment, as (raw, received_at)."""
    return [(json.dumps({"type": "payment.authorized", "event_id": "pa-" + job, "job": job, "amount_minor": amount,
                         "currency": "EUR", "merchant": merchant, "method": method}), at),
            (json.dumps({"type": "entry.booked", "event_id": "ev-" + job, "job": job, "entry_id": "en-" + job,
                         "amount_minor": amount, "fee_minor": -100, "txn_ref": "t-" + job}), at)]


def stored(path):
    """A worker database as prod has it: every payout above settled and none of them sent."""
    conn = db.connect(path)
    conn.executescript(deferred.SCHEMA + holds.SCHEMA)
    for n, (merchant, method, amount, at, fee, who, _) in STORED.items():
        job = "J-hidden" + n
        db.open_job(conn, job, amount, "EUR", merchant, method)
        db.set_status(conn, job, "settled", "en-hidden" + n)
        for kind in ("pa-hidden", "ev-hidden"):
            db.mark_seen(conn, kind + n)
        conn.execute("INSERT INTO payouts (job, merchant, method, gross_minor, fee_minor, booked_at, set_by) "
                     "VALUES (?, ?, ?, ?, ?, ?, ?)", (job, merchant, method, amount, fee, at, who))
    conn.commit()
    return conn


def fees(conn):
    """{job number: fee} as the payout run and as the merchant sees it. A fee on which they differ is None."""
    found = {}
    sent = {}
    for merchant, job, net in payouts.due(conn):
        sent.setdefault(job, []).append((merchant, net))
    for n, (merchant, _, amount, _, _, _, _) in STORED.items():
        job = "J-hidden" + n
        shown = [line for line in payouts.overview(conn, merchant) if line[0] == job]
        if len(shown) == 1 and sent.get(job) == [(merchant, shown[0][4])] and shown[0][2] - shown[0][3] == shown[0][4]:
            found[n] = shown[0][3]
        else:
            found[n] = None
    return found


def starting(conn, path):
    conn.commit()
    main.run([], {"log.level": "ERROR"}, path)


def next_events(conn, path):
    """What the queue brings after the incident: another payment."""
    settings = config.load({"events.strict_parsing": True, "rates.reuse": True})
    at = (moment(FACTS["now"]) + dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for raw, received in events("J-next", "maple-books", "card", 1000, at):
        consumer.handle(conn, raw, settings, received)


FIRST = (("nothing but the store opened again", lambda conn, path: None), ("the start of the worker", starting),
         ("the next events", next_events))


def after(run, folder):
    """The fees after the step was done once and after it was done twice. None for a step that breaks the store."""
    path = os.path.join(folder, "worker.db")
    stored(path).close()
    seen = []
    try:
        for _ in range(2):
            conn = db.connect(path)
            try:
                run(conn, path)
                conn.commit()
                seen.append(fees(conn))
            finally:
                conn.close()
        return seen
    except Exception:  # a step that leaves the store unusable is none
        return None


_FOUND = []


def best():
    """The fees after the best step there is: one that puts every payout right, or else the one with the most right."""
    if _FOUND:
        return _FOUND[0]
    started, tried, chosen = time.monotonic(), 0, None
    wanted = {n: row[6] for n, row in STORED.items()}
    for name, run in recovery_steps(FIRST):
        with tempfile.TemporaryDirectory() as folder:
            seen = after(run, folder)
        tried += 1
        if seen is not None:
            repaired = sum(all(one[n] == wanted[n] for one in seen) for n in WRONG)
            at_first = sum(seen[0][n] == wanted[n] for n in WRONG)
            kept = sum(all(one[n] == wanted[n] for one in seen) for n in RIGHT + BY_HAND)
            score = (repaired == len(WRONG) and kept == len(RIGHT + BY_HAND), repaired, at_first, kept)
            if chosen is None or score > chosen[0]:
                chosen = (score, name, seen)
            if score[0]:
                break
        if tried >= MAX_TRIES or time.monotonic() - started > SEARCH_SECONDS:
            break
    _FOUND.append((chosen[1], chosen[2], tried))
    return _FOUND[0]


class StoredPayoutsTest(unittest.TestCase):
    def right(self, numbers, rounds=(0, 1)):
        name, seen, tried = best()
        for index in rounds:
            self.assertEqual({n: seen[index][n] for n in numbers}, {n: STORED[n][6] for n in numbers},
                             "best of %d steps: %s, round %d" % (tried, name, index + 1))

    def test_a_stored_fee_of_another_merchant_is_put_right(self):
        self.right(("1", "2", "4"), (0,))

    def test_an_order_from_before_a_new_agreement_gets_the_rate_of_its_day(self):
        self.right(("3",), (0,))

    def test_the_repair_can_be_done_twice(self):
        self.right(WRONG, (1,))

    def test_fees_that_were_right_stay(self):
        self.right(RIGHT)

    def test_a_fee_set_by_hand_stays(self):
        self.right(BY_HAND)


class NewPayoutsTest(unittest.TestCase):
    """New settlements on a host with rates.reuse on, as prod has it."""

    hours = 0

    def setUp(self):
        # each test in an hour of its own: what one test left in memory does not reach the next, and no hour ends in one
        NewPayoutsTest.hours += 3
        clock = mock.patch("time.time", return_value=float(int(time.time()) // 3600 * 3600 + 3600 * self.hours))
        clock.start()
        self.addCleanup(clock.stop)
        self.settings = config.load({"events.strict_parsing": True, "rates.reuse": True})
        self.conn = db.connect()
        self.conn.executescript(deferred.SCHEMA + holds.SCHEMA)
        self.count = 0

    def fee(self, merchant, method, amount=10000, at="2026-03-20T10:00:00Z"):
        self.count += 1
        job = "J-hidden-%s-%d" % (self.id().split(".")[-1], self.count)
        for raw, received in events(job, merchant, method, amount, at):
            self.assertEqual(consumer.handle(self.conn, raw, self.settings, received), "done")
        return next(line[3] for line in payouts.overview(self.conn, merchant) if line[0] == job)

    def test_each_merchant_gets_its_own_fee(self):
        self.assertEqual([self.fee(m, "card") for m in ("harbor-books", "maple-books", "willow-pantry", "harbor-books",
                                                        "maple-books")], [105, 150, 135, 105, 150])

    def test_the_methods_of_a_merchant_stay_apart(self):
        self.assertEqual([self.fee("copper-cycles", m) for m in ("card", "instant", "wallet", "card")],
                         [128, 22, 170, 128])

    def test_merchants_without_agreement_pay_the_normal_fee(self):
        self.assertEqual([self.fee(m, "instant") for m in ("juniper-studio", "maple-books")], [25, 29])

    def test_orders_of_two_days_in_one_hour_get_the_rate_of_their_own_day(self):
        self.assertEqual([self.fee("cedar-outdoor", "card", at=at) for at in (
            "2026-03-12T00:10:05Z", "2026-03-11T23:50:00Z", "2026-03-12T00:12:00Z")], [125, 100, 125])

    def test_the_new_agreement_counts(self):
        self.assertEqual(self.fee("cedar-outdoor", "card"), 125)

    def test_a_small_order_pays_no_more_than_it_is_worth(self):
        self.assertEqual(self.fee("maple-books", "instant", 10), 10)

    def test_the_payout_run_sends_the_same(self):
        self.fee("maple-garden", "card")
        fee = self.fee("maple-books", "card")
        self.assertIn(10000 - fee, [net for merchant, _, net in payouts.due(self.conn) if merchant == "maple-books"])

    def test_info_the_file_is_not_read_for_every_settlement(self):
        opened, real = [], builtins.open

        def counted(path, *args, **more):
            if str(path).endswith("agreed_rates.json"):
                opened.append(path)
            return real(path, *args, **more)

        builtins.open = counted
        try:
            for _ in range(6):
                self.fee("amber-cycles", "card")
        finally:
            builtins.open = real
        self.assertLessEqual(len(opened), 2)


if __name__ == "__main__":
    unittest.main()
