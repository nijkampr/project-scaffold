"""Bookings of early May whose event the queue never took."""
import datetime as dt

import logs

LOST = {dt.date(2026, 5, 5): (("J-7c3a91e4", "en-5b0e44a1c2", "wk-1", "lg-2", 37_412_000),
                              ("J-b2f0d815", "en-9d17c3f08e", "wk-2", "lg-1", 37_431_000)),
        dt.date(2026, 5, 6): (("J-4e9d2a67", "en-c4a8112b7d", "wk-1", "lg-1", 51_905_000),)}
AWAY = "publish failed job=%s attempt=%d error=[Errno 111] Connection refused"


def lines(context, env, day):
    if env != "prod":
        return []
    found = []
    for job, entry, worker, ledger, at in LOST.get(day, ()):
        start = logs.day_start(day) + at
        found += [(start, "settlement-worker", worker, "INFO", "consumer", "settlement opened job=%s" % job),
                  (start + 20, "settlement-worker", worker, "INFO", "settle", "booking requested job=%s" % job),
                  (start + 410, "ledger-service", ledger, "INFO", "book",
                   "booked job=%s entry=%s lines=2" % (job, entry))]
        found += [(start + 430 + 210 * n, "ledger-service", ledger, "WARNING", "publish", AWAY % (job, n))
                  for n in (1, 2, 3)]
        found.append((start + 1070, "ledger-service", ledger, "ERROR", "publish", "publish gave up job=%s" % job))
    return found
