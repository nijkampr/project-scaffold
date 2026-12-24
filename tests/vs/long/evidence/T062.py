import datetime as dt

import logs
from rng import Stream

DAYS = (dt.date(2026, 4, 28), dt.date(2026, 4, 29))


def lines(context, env, day):
    if env != "prod" or day not in DAYS:
        return []
    stream = Stream(context.seed, "evidence-t062", day.isoformat())
    found = []
    for hour in (8, 12, 17):
        job, host = "J-" + stream.hex(8), stream.pick(("wk-1", "wk-2"))
        at = logs.day_start(day) + hour * 3600000 + stream.between(0, 1800000)
        for attempt in range(1, 6):
            # each attempt takes the whole time limit, and the next one starts at once
            at += 30000 + stream.between(1, 9)
            found.append((at, "settlement-worker", host, "WARNING", "ledger",
                          "ledger timed out job=%s attempt=%d" % (job, attempt)))
        found.append((at + 2, "settlement-worker", host, "ERROR", "retry", "giving up after 5 attempts"))
    return found
