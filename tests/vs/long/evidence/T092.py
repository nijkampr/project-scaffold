import datetime as dt

import logs
from rng import Stream

COMMITS = [("checkout-api", "2026-03-09T14:10", "Tomas Brandsma", "transfer: give up sooner",
            [("checkout_api/providers/transfer.py", "limit_days=7", "limit_days=2")])]

FIRST, LAST = dt.date(2026, 5, 9), dt.date(2026, 5, 21)


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= LAST:
        return []
    rng = Stream(context.seed, "T092", day.isoformat())
    found = []
    for _ in range(rng.between(2, 4)):
        ms = logs.day_start(day) + rng.between(6, 20) * 3600000 + rng.between(0, 3599999)
        found.append((ms, "checkout-api", rng.pick(("co-1", "co-2")), "INFO", "transfer",
                      "transfer given up order=ord_%s job=J-%s age=%dh" % (rng.hex(8), rng.hex(8), rng.between(49, 60))))
    return found
