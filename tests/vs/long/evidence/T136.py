"""One outbox row of checkout that the queue never takes, after a restart of the queue that has nothing to do with it."""
import datetime as dt

import logs
from rng import Stream

FIRST = dt.date(2026, 6, 18)
LAST = dt.date(2026, 6, 19)


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= LAST:
        return []
    start = logs.day_start(day)
    stream = Stream(context.seed, "stuck-outbox", day.isoformat())
    found, moment = [], start
    if day == FIRST:
        for host in ("co-1", "co-2"):
            found.append((start + 6 * 3600000 + 31 * 60000, "checkout-api", host, "INFO", "boot",
                          "starting version=5.6.1"))
        moment = start + 6 * 3600000 + 41 * 60000
    while moment < start + logs.DAY - 200000:
        found.append((moment, "checkout-api", stream.pick(["co-1", "co-2"]), "WARNING", "outbox",
                      "outbox send failed id=42 error=[Errno 90] Message too long"))
        moment += stream.between(60000, 180000)
    return found
