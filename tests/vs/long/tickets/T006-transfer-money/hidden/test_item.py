import datetime as dt
import json
import unittest

import helpers
from settlement_worker import db, deferred, holds
from settlement_worker.scheduler import jobs, runner


def settled_after_one_day_of_runs(booked, day):
    conn = db.connect()
    conn.executescript(deferred.SCHEMA + holds.SCHEMA)
    db.open_job(conn, "J-1", 100, "EUR", "m")
    deferred.add(conn, "J-1", "en-1", booked)
    schedule = json.loads(helpers.read("settlement-worker", "config/schedule.json"))
    built = jobs.build(conn, set())
    for hour in range(24):
        runner.run_hour(schedule, built, day + dt.timedelta(hours=hour))
    return db.job_row(conn, "J-1")["status"]


class TransferMoney(unittest.TestCase):
    def test_f_yesterdays_booking_is_settled_on_any_weekday(self):
        for n in range(7):
            day = dt.datetime(2026, 3, 23) + dt.timedelta(days=n)
            booked = (day - dt.timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%SZ")
            self.assertEqual(settled_after_one_day_of_runs(booked, day), "settled", day.strftime("%a"))

    def test_f_a_booking_that_waited_for_weeks_is_settled(self):
        day = dt.datetime(2026, 3, 25)
        self.assertEqual(settled_after_one_day_of_runs("2026-02-18T11:00:00Z", day), "settled")

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
