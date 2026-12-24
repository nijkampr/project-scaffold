"""Transfer orders refunded between the booking and the morning run: the worker drops the reversal and the run that
follows settles the job all the same."""
import datetime as dt

import logs
from rng import Stream

FIRST, LAST = dt.date(2026, 3, 28), dt.date(2026, 4, 1)  # the days of the bookings
A_DAY = 2
HOUR = 3600000


def _dropped(context):
    """[(payment, ms of the reversal)]"""
    if not hasattr(context, "_t022"):
        stream = Stream(context.seed, "T022")
        found = []
        for n in range((LAST - FIRST).days + 1):
            day = FIRST + dt.timedelta(days=n)
            start = logs.day_start(day)
            waiting = [p for back in range(logs.SETTLE_LOOKBACK, -1, -1)
                       for p in context.payments("prod", day - dt.timedelta(days=back))
                       if p["method"] == "transfer" and p["deferred"] is not None and p["run"] is not None
                       and start <= p["deferred"] < start + logs.DAY and p["run"] - p["deferred"] > 2 * HOUR]
            for index in range(min(A_DAY, len(waiting))):
                p = waiting[len(waiting) * (2 * index + 1) // (2 * A_DAY)]
                found.append((p, p["deferred"] + stream.between(HOUR // 4, p["run"] - p["deferred"] - HOUR // 2)))
        context._t022 = found
    return context._t022


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= dt.date(2026, 4, 2):
        return []
    start = logs.day_start(day)
    found = []
    for p, at in _dropped(context):
        if not start - 1000 <= at <= start + logs.DAY + 1000:
            continue
        stream = Stream(context.seed, "T022", p["job"])
        wk, lg = stream.pick(logs.HOSTS["prod"]["settlement-worker"]), stream.pick(logs.HOSTS["prod"]["ledger-service"])
        found += [
            (at - 800, "ledger-service", lg, "INFO", "reverse", "reversal booked job=%s entry=%s-r"
             % (p["job"], p["entry"])),
            (at - 780, "ledger-service", lg, "INFO", "publish", "published type=entry.reversed job=%s" % p["job"]),
            (at, "settlement-worker", wk, "WARNING", "refund", "reversal without a settlement job=%s" % p["job"]),
        ]
    return [line for line in found if start <= line[0] < start + logs.DAY]
