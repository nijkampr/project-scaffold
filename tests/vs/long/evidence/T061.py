import datetime as dt

import logs
from rng import Stream

DAYS = (dt.date(2026, 4, 28), dt.date(2026, 4, 29), dt.date(2026, 4, 30))


def lines(context, env, day):
    if env != "prod" or day not in DAYS:
        return []
    stream = Stream(context.seed, "evidence-t061", day.isoformat())
    found = []
    for hour in (9, 11, 13, 16, 20):
        at = logs.day_start(day) + hour * 3600000 + stream.between(0, 3000000)
        host = stream.pick(("co-1", "co-2"))
        found.append((at, "checkout-api", host, "INFO", "provider", "response status=429 payment=pay_%s job=J-%s"
                      % (stream.hex(12), stream.hex(8))))
    return found
