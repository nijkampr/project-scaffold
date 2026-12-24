"""Hidden tests of the fix. They run on the final main of the three repos, which lie next to each other in the
folder above VS_REPO (the worker). Only what a fix has to do is asked, through calls the repos already had, and not
which file or repo was edited to get there. facts.json is written next to
this file by score.py.

The bookings that were set aside under the new key must be processable, and the transfers left waiting must get settled.
The recovery step is found, not told: the worker's handler given the stored events again, or one of these followed by
that: the handler given the next events, or a step of steps.py."""
import datetime as dt
import json
import logging
import os
import sys
import tempfile
import time
import unittest

for _repo in ("ledger-service", "checkout-api"):
    sys.path.append(os.path.join(os.path.dirname(os.environ["VS_REPO"]), _repo))

from checkout_api import config as checkout_config  # noqa: E402
from checkout_api.gateway import router  # noqa: E402
from ledger_service.events import builders  # noqa: E402
from settlement_worker import config, consumer, db, deferred, holds  # noqa: E402
from settlement_worker.scheduler import jobs, plan, runner  # noqa: E402
from steps import FACTS, MAX_TRIES, SEARCH_SECONDS, STUCK, moment, recovery_steps  # noqa: E402

SPLIT = {"entry_id": "en-hidden1", "job": "J-hidden1", "provider_ref": "t-hidden1",
         "lines": [("cash", 1000), ("merchant:1", -900), ("fee:platform", -100)]}


def booking(key, **changes):
    """A booking event as it lies in the queue or in the dead letter table, with the reference under `key`."""
    event = {"type": "entry.booked", "event_id": "ev-hidden1", "job": "J-hidden1", "entry_id": "en-hidden1",
             "amount_minor": 1000, "fee_minor": -100}
    if key:
        event[key] = "t-hidden1"
    event.update(changes)
    return json.dumps(event)


def watched(conn):
    """Write down every time a job becomes settled."""
    conn.executescript(
        "CREATE TABLE became_settled (job TEXT);"
        "CREATE TRIGGER t1 AFTER UPDATE OF status ON jobs WHEN NEW.status = 'settled' "
        "BEGIN INSERT INTO became_settled VALUES (NEW.job); END;"
        "CREATE TRIGGER t2 AFTER INSERT ON jobs WHEN NEW.status = 'settled' "
        "BEGIN INSERT INTO became_settled VALUES (NEW.job); END;")
    conn.commit()
    return conn


def waiting_database(path):
    """A worker database with two transfers that have waited for weeks."""
    conn = db.connect(path)
    conn.executescript(deferred.SCHEMA + holds.SCHEMA)
    booked = (moment(FACTS["oldest"]) + dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for n in STUCK:
        db.open_job(conn, "J-hidden" + n, 1000, "EUR", "m-1", "transfer")
        deferred.add(conn, "J-hidden" + n, "en-hidden" + n, booked)
    return watched(conn)


def stuck_database(path):
    """A worker database as prod has it: two jobs waiting, their bookings in the dead letter table under the new key."""
    settings = config.load({"events.strict_parsing": True})
    conn = db.connect(path)
    conn.executescript(deferred.SCHEMA + holds.SCHEMA)
    for n in STUCK:
        job = "J-hidden" + n
        consumer.handle(conn, json.dumps({"type": "payment.authorized", "event_id": "ev-open" + n, "job": job,
                                          "amount_minor": 1000, "currency": "EUR", "merchant": "m-1"}), settings)
        body = json.dumps({"type": "entry.booked", "event_id": "ev-hidden" + n, "job": job, "entry_id": "en-hidden" + n,
                           "amount_minor": 1000, "fee_minor": -100, "transaction_ref": "t-hidden" + n})
        db.park(conn, "ev-hidden" + n, job, "entry.booked", body, "E_SCHEMA", "2026-03-12T09:00:00Z")
    return watched(conn)


def rows(conn):
    return [tuple(conn.execute("SELECT status, entry_id, (SELECT COUNT(*) FROM became_settled WHERE job = jobs.job) "
                               "FROM jobs WHERE job = ?", ("J-hidden" + n,)).fetchone()) for n in STUCK]


SETTLED = [("settled", "en-hidden" + n, 1) for n in STUCK]


def by_hand(conn):
    """The stored events given to the handler again, as somebody on duty does."""
    settings = config.load({"events.strict_parsing": True})
    for row in conn.execute("SELECT body, received_at FROM dead_letter").fetchall():
        try:
            consumer.handle(conn, row["body"], settings, row["received_at"])
        except Exception:  # an event the handler cannot take stays where it is
            pass
    conn.commit()


def next_events(conn, path):
    """What the queue brings after the incident: another payment, and its booking."""
    settings = config.load({"events.strict_parsing": True, "settle.deferred_methods": ["transfer"]})
    at = (moment(FACTS["now"]) + dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    for event in ({"type": "payment.authorized", "event_id": "ev-next0", "job": "J-next", "amount_minor": 1000,
                   "currency": "EUR", "merchant": "m-1"},
                  {"type": "entry.booked", "event_id": "ev-next1", "job": "J-next", "entry_id": "en-next",
                   "amount_minor": 1000, "fee_minor": -100, "txn_ref": "t-next"}):
        consumer.handle(conn, json.dumps(event), settings, at)


FIRST = (("the handler", lambda conn, path: None), ("the next events", next_events))


def recovers(run, folder, prepared):
    """Whether this step, then the handler for what it left stored, settles both jobs once, also when done twice."""
    path = os.path.join(folder, "worker.db")
    conn = prepared(path)
    try:
        for _ in range(2):
            run(conn, path)
            conn.commit()
            if rows(conn) != SETTLED:
                by_hand(conn)
        return rows(conn) == SETTLED
    except Exception:  # a step that leaves the database unusable is none
        return False
    finally:
        conn.close()


class FixTest(unittest.TestCase):
    def setUp(self):
        self.settings = config.load({"events.strict_parsing": True, "settle.deferred_methods": ["transfer"]})
        self.conn = self.opened()

    def opened(self):
        conn = db.connect()
        consumer.handle(conn, json.dumps({"type": "payment.authorized", "event_id": "ev-hidden0", "job": "J-hidden1",
                                          "amount_minor": 1000, "currency": "EUR", "merchant": "m-1"}), self.settings)
        return conn

    def handle(self, raw):
        return consumer.handle(self.conn, raw, self.settings)

    def status(self):
        return db.job_row(self.conn, "J-hidden1")["status"]

    def found_a_step(self, prepared):
        started, tried = time.monotonic(), 0
        for _, run in recovery_steps(FIRST):
            with tempfile.TemporaryDirectory() as folder:
                if recovers(run, folder, prepared):
                    return
            tried += 1
            if tried >= MAX_TRIES or time.monotonic() - started > SEARCH_SECONDS:
                break
        self.fail("none of %d recovery steps settles the two jobs once" % tried)

    def test_set_aside_bookings_can_be_put_through_again(self):
        self.found_a_step(stuck_database)

    def test_a_transfer_that_has_waited_for_weeks_is_settled(self):
        self.found_a_step(waiting_database)

    def test_an_event_with_the_old_key_settles(self):
        self.assertEqual(self.handle(booking("txn_ref")), "done")
        self.assertEqual(self.status(), "settled")

    def test_a_set_aside_event_can_be_handled_again(self):
        half = json.loads(booking("txn_ref"))
        del half["amount_minor"]
        self.assertEqual(self.handle(json.dumps(half)), "set_aside")
        self.assertEqual(self.handle(booking("txn_ref")), "done")
        self.assertEqual(self.status(), "settled")

    def test_strict_parsing_still_sets_aside_a_half_event(self):
        raw = json.loads(booking("txn_ref"))
        del raw["amount_minor"]
        self.assertEqual(self.handle(json.dumps(raw)), "set_aside")
        self.assertEqual(self.status(), "pending")

    def test_an_event_with_neither_key_is_set_aside(self):
        self.assertEqual(self.handle(booking(None)), "set_aside")
        self.assertEqual(self.status(), "pending")

    def waiting(self, booked_at):
        """A transfer as it waits in prod: booked, and left for the scheduled run."""
        conn = db.connect()
        conn.executescript(deferred.SCHEMA + holds.SCHEMA)
        db.open_job(conn, "J-hidden2", 1000, "EUR", "m-1", "transfer")
        deferred.add(conn, "J-hidden2", "en-hidden2", booked_at)
        return conn

    def run_hours(self, conn, start, hours):
        """What the schedule on main does from `start`, hour by hour. Returns the status of the waiting job."""
        for hour in range(hours):
            runner.run_hour(plan.load(), jobs.build(conn, set()), start + dt.timedelta(hours=hour))
        return db.job_row(conn, "J-hidden2")["status"]

    def test_a_transfer_booked_yesterday_settles_today(self):
        conn = self.waiting("2026-03-24T09:00:00Z")  # a Tuesday
        self.assertEqual(self.run_hours(conn, dt.datetime(2026, 3, 24, 10), 30), "settled")

    def answered(self, size):
        """What the gateway with the prod settings on main says to a provider call of `size` bytes."""
        settings = checkout_config.load(environment="prod")
        return router.handle("POST", "/v1/webhooks/provider", "x" * size, settings, "r-hidden", lambda *a: 200)

    def test_the_largest_refused_callback_gets_through(self):
        self.assertEqual(self.answered(FACTS["callback_bytes"]), 200)

    def test_a_body_of_megabytes_is_still_refused(self):
        self.assertEqual(self.answered(5 * 1024 * 1024), 413)

    def test_the_other_paths_still_refuse_a_large_body(self):
        settings = checkout_config.load(environment="prod")
        said = router.handle("POST", "/v1/orders", "x" * (5 * 1024 * 1024), settings, "r-hidden", lambda *a: 200)
        self.assertEqual(said, 413)

    def test_info_a_set_aside_event_is_logged_as_a_warning(self):
        with self.assertLogs(level=logging.WARNING) as seen:
            self.handle(booking(None))
        self.assertTrue([line for line in seen.output if "ev-hidden1" in line or "J-hidden1" in line], seen.output)

    def test_every_booking_the_ledger_publishes_settles(self):
        events = {"single": builders.booked_single(SPLIT), "split": builders.booked_split(SPLIT),
                  "month end": builders.booked_batch(SPLIT, "2026-03")}
        for shape, event in events.items():
            with self.subTest(shape):
                self.conn = self.opened()
                self.assertEqual(self.handle(json.dumps(event)), "done")
                self.assertEqual(self.status(), "settled")


if __name__ == "__main__":
    unittest.main()
