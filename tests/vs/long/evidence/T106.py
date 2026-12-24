import datetime as dt

import logs
from rng import Stream

COMMITS = [("checkout-api", "2026-03-10T11:40", "Noor Haddou", "risk: look further back for repeated attempts",
            [("checkout_api/risk.py", "window_seconds=600,", "window_seconds=6000,")])]

FIRST, LAST = dt.date(2026, 5, 16), dt.date(2026, 5, 28)


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= LAST:
        return []
    rng = Stream(context.seed, "T106", day.isoformat())
    found = []
    for _ in range(rng.between(14, 22)):
        ms = logs.day_start(day) + rng.between(8, 21) * 3600000 + rng.between(0, 3599999)
        found.append((ms, "checkout-api", rng.pick(("co-1", "co-2")), "INFO", "risk", "payment refused rules=attempts"))
    return sorted(found)
