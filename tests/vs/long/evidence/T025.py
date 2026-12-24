"""Settlements that a person held by hand and that were completed all the same: card payments held before the booking,
and transfers held while they waited for the morning run."""
import datetime as dt

import logs
from rng import Stream

FIRST, LAST = dt.date(2026, 3, 30), dt.date(2026, 4, 1)  # the days the payments start or are booked


def _held(context):
    """[(payment, ms of the hold)]"""
    if not hasattr(context, "_t025"):
        stream = Stream(context.seed, "T025")
        found = []
        for n in range((LAST - FIRST).days + 1):
            day = FIRST + dt.timedelta(days=n)
            start = logs.day_start(day)
            paid = [p for p in context.payments("prod", day)
                    if p["method"] == "card" and p["authorised"] is not None
                    and any(line[5] == "settlement complete job=%s entry=%s" % (p["job"], p["entry"])
                            for line in p["lines"])]
            payment = paid[len(paid) // 3]
            found.append((payment, payment["authorised"] + 5))
            waiting = [p for back in range(logs.SETTLE_LOOKBACK, -1, -1)
                       for p in context.payments("prod", day - dt.timedelta(days=back))
                       if p["method"] == "transfer" and p["deferred"] is not None and p["run"] is not None
                       and start <= p["deferred"] < start + logs.DAY and p["run"] - p["deferred"] > 3600000]
            if waiting:
                payment = waiting[len(waiting) // 2]
                found.append((payment, payment["deferred"] + stream.between(60000, 1800000)))
        context._t025 = found
    return context._t025


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= dt.date(2026, 4, 2):
        return []
    start = logs.day_start(day)
    return [(at, "settlement-worker", Stream(context.seed, "T025", p["job"]).pick(
             logs.HOSTS["prod"]["settlement-worker"]), "INFO", "holds",
             "settlement held job=%s reason=manual" % p["job"])
            for p, at in _held(context) if start <= at < start + logs.DAY]
