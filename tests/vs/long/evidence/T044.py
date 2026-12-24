"""The receipts prod queues, and a morning on which one host restarted twice around the same order."""
import datetime as dt

import logs
from rng import Stream

FIRST, LAST = dt.date(2026, 4, 4), dt.date(2026, 4, 17)
THRICE = dt.date(2026, 4, 14)
ORDER, JOB = "ord_4b7e19c2", "J-6a20f8d4"


def _queued(order):
    return "message queued template=receipt order=%s" % order


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= LAST:
        return []
    start, found = logs.day_start(day), []
    for back in range(logs.SETTLE_LOOKBACK, -1, -1):
        for p in context.payments(env, day - dt.timedelta(days=back)):
            for ms, service, host, _, component, message in p["lines"]:
                if component == "orders" and message.startswith("order status=paid ") and start <= ms < start + logs.DAY - 5:
                    found.append((ms + 4, service, host, "INFO", "notify", _queued(p["order"])))
    if day == THRICE:
        stream = Stream(context.seed, "long", "three-receipts")
        host = logs.HOSTS[env][logs.CO][1]
        at = start + 8 * 3600000 + 1260000
        version = context.running(logs.CO, env, at)["version"]
        found += [
            (at, logs.CO, host, "INFO", "orders", "order received order=%s payment=pay_%s job=%s shop=willow-books "
             "amount=3890 items=2 method=instant" % (ORDER, stream.hex(12), JOB)),
            (at + 61000, logs.CO, host, "INFO", "orders", "order status=paid job=%s" % JOB),
            (at + 61004, logs.CO, host, "INFO", "notify", _queued(ORDER)),
            (at + 410000, logs.CO, host, "INFO", "boot", "starting version=%s" % version),
            (at + 432000, logs.CO, host, "INFO", "notify", _queued(ORDER)),
            (at + 1150000, logs.CO, host, "INFO", "boot", "starting version=%s" % version),
            (at + 1171000, logs.CO, host, "INFO", "notify", _queued(ORDER)),
        ]
    return found
