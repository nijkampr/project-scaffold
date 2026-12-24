"""Early May: a booking request sent again after a time-out, and booked again."""
import datetime as dt

import logs

TWICE = {dt.date(2026, 5, 4): (("J-58c1f0ba", "en-2a7f9c1140", "en-6dd03b8e52", "wk-1", "lg-1", "lg-2", 30_844_000),),
         dt.date(2026, 5, 6): (("J-a93e7d24", "en-f1b6470c9a", "en-0c8ea5d713", "wk-2", "lg-2", "lg-1", 61_377_000),)}


def lines(context, env, day):
    if env != "prod":
        return []
    found = []
    for job, first, second, worker, host, other, at in TWICE.get(day, ()):
        start = logs.day_start(day) + at
        found += [(start, "settlement-worker", worker, "INFO", "settle", "booking requested job=%s" % job),
                  (start + 30_040, "settlement-worker", worker, "WARNING", "ledger",
                   "ledger timed out job=%s attempt=1" % job),
                  (start + 30_070, "settlement-worker", worker, "INFO", "settle", "booking requested job=%s" % job),
                  (start + 30_350, "ledger-service", other, "INFO", "book",
                   "booked job=%s entry=%s lines=2" % (job, second)),
                  (start + 31_900, "ledger-service", host, "INFO", "book",
                   "booked job=%s entry=%s lines=2" % (job, first))]
    return found
