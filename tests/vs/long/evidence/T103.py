import datetime as dt

import logs
from rng import Stream

# days on which a checkout host was restarted while messages were going out
DAYS = (dt.date(2026, 5, 19), dt.date(2026, 5, 23), dt.date(2026, 5, 27))


def lines(context, env, day):
    if env != "prod" or day not in DAYS:
        return []
    rng = Stream(context.seed, "T103", day.isoformat())
    host = rng.pick(("co-1", "co-2"))
    restart = logs.day_start(day) + rng.between(6, 8) * 3600000 + rng.between(0, 3599999)
    orders = ["ord_%s" % rng.hex(8) for _ in range(rng.between(2, 3))]
    found = [(restart, "checkout-api", host, "INFO", "boot", "starting version=5.6.1")]
    for number, order in enumerate(orders):
        for at in (restart - 240000 + number * 20000, restart + 90000 + number * 20000):
            found.append((at, "checkout-api", host, "INFO", "notify",
                          "message queued template=receipt order=%s" % order))
    return sorted(found)
