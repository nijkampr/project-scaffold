import datetime as dt

import logs
from rng import Stream

COMMITS = [("checkout-api", "2026-03-10T09:25", "Ilse Verhoeven", "instant: do not keep approvals waiting",
            [("checkout_api/providers/instant.py", "limit_seconds=900", "limit_seconds=90")])]

FIRST, LAST = dt.date(2026, 5, 9), dt.date(2026, 5, 21)


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= LAST:
        return []
    rng = Stream(context.seed, "T099", day.isoformat())
    found = []
    for _ in range(rng.between(5, 9)):
        ms = logs.day_start(day) + rng.between(7, 22) * 3600000 + rng.between(0, 3599999)
        found.append((ms, "checkout-api", rng.pick(("co-1", "co-2")), "INFO", "instant",
                      "instant approval expired payment=pay_%s job=J-%s age=%ds"
                      % (rng.hex(12), rng.hex(8), rng.between(91, 170))))
    return found
